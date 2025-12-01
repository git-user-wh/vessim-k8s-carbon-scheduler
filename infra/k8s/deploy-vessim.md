## Deploy Vessim to Kubernetes

Step by step guide to deploy either the whole Vessim repo or a python application using Vessim as an import.

1. Create a Dockerfile.
2. Create requirements.txt with needed requirements.
3. Build the image.
4. Create Kubernetes manifest (deploy.yaml)
5. Deploy to Kubernetes.

#### Dockerfile
```
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .

CMD ["python", "app.py"]
```
This is the Dockerfile for a python app using vessim to run a simulation. For the full repo you have to change "COPY app.py ."
to "COPY . ." to copy the full code, and adjust the start command.

#### Requirements.txt
```
vessim
psutil
fastapi
uvicorn
```

#### Image Building 

``` docker build -t vessim:latest . ```
Build the image locally it should be available in Docker Desktop automatically.

##### deploy.yaml

```
apiVersion: apps/v1
kind: Deployment
metadata:
  name: vessim
spec:
  replicas: 1
  selector:
    matchLabels:
      app: vessim
  template:
    metadata:
      labels:
        app: vessim
    spec:
      containers:
      - name: vessim
        image: vessim:latest
        imagePullPolicy: Never
```
Deploy using the just created image. Use imagePullPolicy:Never to get local images not downloaded ones.

#### Deploying to Kubernetes

``` kubectl apply -f deployment.yaml ```
Execute the deploy.yaml manifest.
