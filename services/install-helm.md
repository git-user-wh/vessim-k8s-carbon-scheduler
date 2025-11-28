# Installing Helm in WSL for Use With Docker Desktop Kubernetes

For easier deployment of Prometheus, Kepler, and later our vessim-sim service, we use Helm.  
You can install Helm directly in the WSL distro that integrates with your Docker Desktop Kubernetes setup.

## 1. Check Your WSL Kubernetes Access

Make sure `kubectl` works in your WSL shell:

```bash
kubectl get nodes
```

if this fails, open Docker Desktop and check:

**Settings → Resources → WSL Integration**

Enable integration for your Linux distro.

## 2. Install Linuxbrew

Helm can be installed through Linuxbrew.
Follow the Linuxbrew install instructions here:

https://docs.brew.sh/Homebrew-on-Linux

After installing, reload your shell or source the Brew environment as shown in the guide.

## 3. Install Helm With Linuxbrew

Run:

```bash
brew install helm
```

Verify:

```bash
helm version
```

If you see a version string, Helm is ready to use with your local Kubernetes cluster.