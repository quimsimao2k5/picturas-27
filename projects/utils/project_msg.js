const { send_rabbit_msg, broadcast_rabbit_msg, read_rabbit_msg } = require('./rabbit_mq')

const queues = {
    'cut': 'cut_queue',
    'scale': 'scale_queue',
    'border': 'border_queue',
    'saturation': 'saturation_queue',
    'brightness': 'brightness_queue',
    'contrast': 'contrast_queue',
    'binarization': 'binarization_queue',
    'resize': 'resize_queue',
    'rotate': 'rotate_queue',
    'cut_ai': 'cut_ai_queue',
    'upgrade_ai': 'upgrade_ai_queue',
    'bg_remove_ai': 'bg_remove_ai_queue',
    'text_ai': 'text_ai_queue',
    'obj_ai': 'obj_ai_queue',
    'people_ai': 'people_ai_queue',
    'expand_ai': 'expand_ai_queue',
    'anonymize': 'anonymize_queue',
    'reframe': 'reframe_queue',
    'watermark': 'watermark_queue',
    'video_fast': 'video_fast_queue',
    'video_subtitles': 'video_subtitles_queue',
    'video_vision': 'video_vision_queue',
    'video_failed': 'video_failed_queue',
    'project': 'project_queue',
    'ws': 'ws_queue'
}

// Quorum queues have two priorities: up to 4 is normal, from 5 on is high. High goes
// first but does not starve the other, so free users still get their turn.
const PREMIUM_PRIORITY = 5;

// Each image tool has its own queue; videos say which one they go to (videoLane)
function send_msg_tool(msg_id, timestamp, og_img_uri, new_img_uri, tool, params, { lane = tool, premium = false } = {}) {
    const queue = queues[lane];
    const msg = {
        "messageId": msg_id,
        "timestamp": timestamp,
        "procedure": tool,
        "parameters": {
            "inputImageURI": og_img_uri,
            "outputImageURI": new_img_uri,
            ... params
        }
    };

    send_rabbit_msg(msg, queue, premium ? { priority: PREMIUM_PRIORITY } : {});
}

// Tells the video workers to stop these jobs, or to skip them if still in a queue
function send_msg_cancel(msg_ids) {
    if (msg_ids.length > 0) broadcast_rabbit_msg({ "cancel": msg_ids });
}

function send_msg_client(msg_id, timestamp, user) {
    const queue = queues['ws'];
    const msg = {
        "messageId": msg_id,
        "timestamp": timestamp,
        "user": user,
        "status": 'success'
    };

    send_rabbit_msg(msg, queue);
}

function send_msg_client_error(msg_id, timestamp, user, error_code, error_msg) {
    const queue = queues['ws'];
    const msg = {
        "messageId": msg_id,
        "timestamp": timestamp,
        "user": user,
        "status": "error",
        "errorCode": error_code,
        "errorMsg": error_msg
    };

    send_rabbit_msg(msg, queue);
}

function send_msg_client_preview(msg_id, timestamp, user, url) {
    const queue = queues['ws'];
    const msg = {
        "messageId": msg_id,
        "timestamp": timestamp,
        "status": 'success',
        "user": user,
        "img_url": url
    };

    send_rabbit_msg(msg, queue);
}

function send_msg_client_preview_error(msg_id, timestamp, user, error_code, error_msg) {
    const queue = queues['ws'];
    const msg = {
        "messageId": msg_id,
        "timestamp": timestamp,
        "user": user,
        "status": "error",
        "errorCode": error_code,
        "errorMsg": error_msg
    };

    send_rabbit_msg(msg, queue);
}

function read_msg(callback){
    read_rabbit_msg(queues['project'], callback);
    // Videos whose worker died every time come back here, as they were sent
    read_rabbit_msg(queues['video_failed'], (msg) => {
        const { messageId } = JSON.parse(msg.content.toString());
        const error = { "code": 2009, "msg": "The video could not be processed after several attempts" };
        const answer = { "correlationId": messageId, "status": "error", "error": error };
        callback({ content: Buffer.from(JSON.stringify(answer)) });
    });
}

function send_msg_project_op({ projectId, ownerId, op }) {
  const queue = queues["ws"];
  const msg = {
    type: "project-op",
    projectId,
    ownerId,
    op, // payload da operação 
    timestamp: Date.now(),
    status: "success",
  };
  send_rabbit_msg(msg, queue);
}

module.exports = { send_msg_tool, send_msg_cancel, send_msg_client, send_msg_client_error, send_msg_client_preview, send_msg_client_preview_error, read_msg, send_msg_project_op };