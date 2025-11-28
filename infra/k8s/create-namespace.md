# Create a Development Namespace

You can use the default namespace in the single-node cluster, but it’s cleaner to keep your work in a separate namespace. This keeps test workloads isolated and makes it easier to manage resources.

## 1. Create the Namespace

Run:

```bash
kubectl create namespace dev
```

Check that it exists:

```bash
kubectl get ns
```

## 2. Use the Namespace

You can target the namespace directly when applying manifests:

```bash
kubectl apply -f deployment.yaml -n dev
```

Or set it as the default namespace for your current context:

```bash
kubectl config set-context --current --namespace=dev
```

Now any `kubectl apply`, `kubectl get`, or `kubectl logs` commands will use `dev` unless you override it.