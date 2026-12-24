FROM ubuntu:22.04
COPY . /app
WORKDIR /app
RUN apt-get update && apt-get install -y libssl-dev
RUN pip3 install -r requirements.txt
