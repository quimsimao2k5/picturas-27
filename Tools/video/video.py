"""PictuRAS video microservice (RabbitMQ worker).

Receives the video and the whole effect pipeline in a single message, processes
it in a child process (job.py) and replies to the projects orchestrator on
project_queue. Progress is sent straight to the WebSocket gateway (ws_queue),
as a percentage.

Unlike the image tools, the message is only acknowledged after the job ends:
if the worker dies midway, RabbitMQ redelivers it, up to the delivery limit of
the queue (rabbitMQ/definitions.json).

The same image runs once per queue (VIDEO_QUEUE), so quick edits, subtitles and
computer vision do not wait for each other. `projects` picks the queue, and tells
every worker on the picturas_control exchange which messages were cancelled.
"""
import datetime
import json
import os
import signal
import sys
import time
import uuid
from collections import deque
from pathlib import Path

import pika
import pytz

import utils.env as env
from job import CODES, Job, time_limit
from video_processor import InvalidVideo, probe

EXCHANGE = "picturas"
CONTROL_EXCHANGE = "picturas_control"
VIDEO_QUEUE = os.getenv("VIDEO_QUEUE", "video_fast_queue")
PROJECT_QUEUE = "project_queue"
WS_QUEUE = "ws_queue"
MICROSERVICE = "picturas-video-tool-ms"
MAX_JOB_SECONDS = float(os.getenv("VIDEO_MAX_JOB_SECONDS", "7200"))
ALIVE_FILE = Path(os.getenv("ALIVE_FILE", "/tmp/alive"))  # touched for the health check


def now():
    return datetime.datetime.now(pytz.utc)


def log(text):
    print(f"[video] {text}", flush=True)


def connect():
    credentials = pika.PlainCredentials(env.RABBITMQ_USERNAME, env.RABBITMQ_PASSWORD)
    params = pika.ConnectionParameters(
        env.RABBITMQ_HOST, int(env.RABBITMQ_PORT), "/", credentials, heartbeat=60)
    for _ in range(30):
        try:
            return pika.BlockingConnection(params)
        except pika.exceptions.AMQPConnectionError:
            time.sleep(2)
    raise RuntimeError("Could not connect to RabbitMQ")


class VideoWorker:
    def __init__(self, connection):
        self._connection = connection
        self._channel = connection.channel()
        # one video at a time per replica; parallelism comes from replicas
        self._channel.basic_qos(prefetch_count=1)
        control = self._channel.queue_declare(queue="", exclusive=True).method.queue
        self._channel.queue_bind(queue=control, exchange=CONTROL_EXCHANGE)
        self._channel.basic_consume(queue=control, on_message_callback=self.on_control, auto_ack=True)
        # the queue and its limits are declared in rabbitMQ/definitions.json
        self._channel.basic_consume(queue=VIDEO_QUEUE, on_message_callback=self.on_job)
        self._cancelled = deque(maxlen=1000)  # also jobs still waiting in the queue
        self._job = None

    def on_control(self, ch, method, properties, body):
        try:
            cancelled = json.loads(body)["cancel"]
        except (ValueError, KeyError, TypeError):
            return
        self._cancelled.extend(cancelled)
        if self._job and self._msg_id in cancelled:
            log(f"msg={self._msg_id} cancelled")
            self._job.stop()

    def on_job(self, ch, method, properties, body):
        self._tag, self._started = method.delivery_tag, now()
        try:
            info = json.loads(body)
            self._msg_id = info["messageId"]
            params = info["parameters"]
            self._input, self._output = params["inputImageURI"], params["outputImageURI"]
        except (ValueError, KeyError, TypeError) as e:
            log(f"invalid message discarded: {e}")
            return self._ack()
        tools = params.get("tools") or []
        self._preview, self._progress_to = bool(params.get("preview")), params.get("progress") or {}
        log(f"msg={self._msg_id} preview={self._preview} tools={[t.get('procedure') for t in tools]} "
            f"redelivered={method.redelivered}")

        if self._msg_id in self._cancelled:
            log(f"msg={self._msg_id} was cancelled before starting")
            return self._ack()
        if info.get("procedure") != "video":
            self._reply_error(CODES["wrong_procedure"], "The procedure received does not fit into this tool")
            return self._ack()
        try:
            limit = time_limit(probe(self._input), MAX_JOB_SECONDS)
        except InvalidVideo as e:
            self._reply_error(CODES["invalid_video"], str(e))
            return self._ack()
        self._job = Job({"input": self._input, "output": self._output, "tools": tools,
                         "preview": self._preview}, limit)

    def step(self):
        """Talks to RabbitMQ and moves the current job forward."""
        self._connection.process_data_events(time_limit=0.2 if self._job else 5)
        ALIVE_FILE.touch()
        if not self._job:
            return
        cancelled = self._msg_id in self._cancelled
        for event in self._job.events():
            if cancelled:
                continue  # nobody is waiting for it
            if event["event"] == "progress":
                self._send_progress(event["percent"])
            elif event["event"] == "error":
                log(f"msg={self._msg_id} failed code={event['code']}: {event['message']}")
                self._reply_error(event["code"], event["message"])
            else:
                result = event["result"]
                if result.get("notice"):
                    self._send_progress(100, result["notice"])
                self._reply_success(result)
                log(f"msg={self._msg_id} ok t={(now() - self._started).total_seconds():.1f}s")
        if self._job.finished:
            self._job = None
            self._ack()

    def run(self):
        log(f"waiting for jobs on {VIDEO_QUEUE}")
        try:
            while True:
                self.step()
        finally:
            # stopped or disconnected: RabbitMQ gives the message to another worker
            if self._job:
                self._job.close()

    def _ack(self):
        self._channel.basic_ack(delivery_tag=self._tag)

    def _publish(self, queue, msg):
        self._channel.basic_publish(exchange=EXCHANGE, routing_key=queue, body=json.dumps(msg))

    def _reply(self, status, **content):
        self._publish(PROJECT_QUEUE, {
            "messageId": f"video-{uuid.uuid4()}",
            "correlationId": self._msg_id,
            "timestamp": now().isoformat(),
            "status": status,
            **content,
        })

    def _metadata(self, **extra):
        return {"processingTime": (now() - self._started).total_seconds() * 1000,
                "microservice": MICROSERVICE, **extra}

    def _reply_success(self, result):
        output = {"type": result.get("output_type", "video"),
                  "imageURI": result.get("output_path", self._output)}
        if output["type"] == "frames":
            output["frames"] = result["frames"]
        self._reply("success", output=output, metadata=self._metadata(video=result))

    def _reply_error(self, code, message):
        self._reply("error", metadata=self._metadata(), error={
            "code": code,
            "message": message,
            "msg": message,  # the orchestrator reads error.msg
            "details": {"inputFileURI": self._input},
        })

    def _send_progress(self, percent, notice=None):
        if not self._progress_to.get("user"):
            return
        self._publish(WS_QUEUE, {
            "messageId": f"update-client-video-progress-{uuid.uuid4()}",
            "timestamp": now().isoformat(),
            "status": "success",
            "user": self._progress_to["user"],
            "projectId": self._progress_to.get("projectId"),
            "imgId": self._progress_to.get("imgId"),
            "preview": self._preview,
            "percent": percent,
            "notice": notice,  # optional message for the user
        })


if __name__ == "__main__":
    # `docker stop`: leave through `finally`, so the running job is stopped too
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))
    VideoWorker(connect()).run()
