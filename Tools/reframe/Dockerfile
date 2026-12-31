FROM python:3.11-slim

WORKDIR /app

COPY ./utils ./utils
COPY ./reframe/requirements.txt .
RUN pip install --no-cache-dir -r ./utils/requirements.txt -r requirements.txt

COPY ./vision ./vision
COPY ./reframe .

CMD [ "python", "-u", "reframe.py" ]
