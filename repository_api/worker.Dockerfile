FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends libexpat1
RUN pip install pymongo boto3 'celery[redis]>=5.3,<6' 'pydantic[email]>=2,<3' pyproj rasterio requests
