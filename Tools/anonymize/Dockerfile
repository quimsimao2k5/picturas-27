FROM python:3.11-slim

WORKDIR /app

COPY ./utils ./utils
COPY ./anonymize/requirements.txt .
RUN pip install --no-cache-dir -r ./utils/requirements.txt -r requirements.txt

COPY ./vision ./vision
COPY ./anonymize .

CMD [ "python", "-u", "anonymize.py" ]
