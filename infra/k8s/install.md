# Installation (Windows + Docker Desktop + Kubernetes)

This setup gives you Docker Desktop with the WSL 2 backend and a single-node Kubernetes cluster. It’s enough for local development and testing.

## 1. Install Docker Desktop (with WSL 2)

Follow the official guide:  
https://docs.docker.com/desktop/setup/install/windows-install/

During installation, make sure WSL 2 is enabled when Docker asks for it.

## 2. Enable Kubernetes in Docker Desktop

1. Open Docker Desktop.  
2. Click the **cogwheel** (Settings).  
3. Go to **Kubernetes**.  
4. Turn on **Enable Kubernetes**.  
5. In **Cluster Settings**, pick **Kubeadm**.  
6. Apply the changes and wait until the cluster becomes ready.

This gives you a single-node cluster managed by Docker Desktop. For now, this is enough for development and testing.

You can check the cluster with:

```bash
kubectl get nodes
kubectl get ns
```