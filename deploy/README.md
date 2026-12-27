# Container and cluster execution

Run the ten-case rule classifier benchmark. Require at least 90% exact match and 0.93 F1. These thresholds apply to synthetic classification only. The original API and dashboard Docker Compose workflow remains separate.

This is a short-lived batch workload. It uses bundled data and no model endpoint. The container prints JSON to stdout and exits nonzero on regression. No network services, device mounts or AWS permissions inside the pod are needed. Only the local operator uses the AWS CLI. No infrastructure is created by CI.

## Local smoke test

Run from the repository root using Python 3.12 and Docker.

```bash
python3 -m deploy.check
docker build -f deploy/Dockerfile -t system-classifier:local .
docker run --rm --read-only --network=none --cap-drop=ALL system-classifier:local
```

The Dockerfile copies an explicit allowlist. Its companion ignore file also limits the build context. Do not put private material in the allowed paths.

## Local Kubernetes

Use a disposable kind cluster with kubectl pointed to it. Load the image on the cluster before creating the Job. The Job gets a unique suffix on every run.

```bash
kind load docker-image system-classifier:local
job=$(kubectl create -f deploy/job.json -o name)
kubectl wait --for=condition=complete "$job" --timeout=180s
kubectl logs "$job"
kubectl delete "$job"
```

For other clusters, render the manifest with an image your nodes can pull. The Job uses a non-root UID, a read-only root filesystem, resource limits, a 120-second deadline and no service account token. The manifest does not enforce network isolation. Apply your cluster’s egress policy if needed.

## Amazon ECR and EKS

Use an existing private ECR repository named **system-classifier**, a dedicated namespace and an existing EKS cluster with Linux amd64 nodes. Use a clean, reviewed checkout. AWS CLI v2, Docker, Git, Python 3 and kubectl must be available. The script targets standard commercial AWS regions. Preview first.

```bash
bash deploy/eks.sh
export AWS_ACCOUNT_ID=123456789012 AWS_REGION=us-east-1
export EKS_CLUSTER=replace-me K8S_NAMESPACE=replace-me
# Only after checking the account, region, cluster, namespace and costs
bash deploy/eks.sh --run
```

The operator needs EKS cluster description access, ECR login, repository/image metadata and push permissions, plus namespace access to create and observe Jobs and read pod logs. The node role needs image pull access. Use short-lived credentials. Do not commit keys or kubeconfig.

The script verifies account and namespace authorization, creates temporary local configuration, builds and pushes a uniquely tagged image, resolves the ECR digest and submits that exact digest to EKS. It waits for completion and prints logs. If the job times out, check pod events, node architecture, image access and resource availability. The Job expires ten minutes after completion. ECR storage persists and can incur charges. Configure lifecycle retention separately. No cluster, IAM role, load balancer, registry or namespace is provisioned.

## Verification

```bash
python3 -m pip install kubernetes-validate==1.37.0
python3 deploy/verify_job.py
```

The container workflow checks the Kubernetes 1.34 schema and pod restrictions, runs the Python regression and builds and runs the image. Live AWS deployment is deliberately manual.

[AWS ECR push guide](https://docs.aws.amazon.com/AmazonECR/latest/userguide/docker-push-ecr-image.html) · [EKS kubeconfig](https://docs.aws.amazon.com/eks/latest/userguide/create-kubeconfig.html) · [Kubernetes Jobs](https://kubernetes.io/docs/concepts/workloads/controllers/job/)
