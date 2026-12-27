#!/usr/bin/env bash
# Run from the repository root. No cloud calls without explicit --run.
set -euo pipefail
name=system-classifier
if [[ ${1:-} != --run ]]; then
  echo "Preview only: build $name, push to existing ECR, create one EKS Job and stream the result."
  echo "Set AWS_ACCOUNT_ID, AWS_REGION, EKS_CLUSTER and K8S_NAMESPACE, then pass --run."
  exit 0
fi
: "${AWS_ACCOUNT_ID:?}" "${AWS_REGION:?}" "${EKS_CLUSTER:?}" "${K8S_NAMESPACE:?}"
[[ $AWS_ACCOUNT_ID =~ ^[0-9]{12}$ && $AWS_REGION =~ ^[a-z0-9-]+$ ]]
[[ $K8S_NAMESPACE =~ ^[a-z0-9][a-z0-9-]*$ && $EKS_CLUSTER =~ ^[a-zA-Z0-9][a-zA-Z0-9_-]*$ ]]
export AWS_DEFAULT_REGION="$AWS_REGION"
for tool in aws docker kubectl python3 git; do command -v "$tool" >/dev/null; done
[[ "$(aws sts get-caller-identity --query Account --output text)" == "$AWS_ACCOUNT_ID" ]] || {
  echo 'Wrong AWS account' >&2; exit 2;
}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export KUBECONFIG="$tmp/config"
aws eks update-kubeconfig --name "$EKS_CLUSTER" --region "$AWS_REGION" --kubeconfig "$KUBECONFIG"
k=(kubectl --namespace "$K8S_NAMESPACE")
"${k[@]}" auth can-i create jobs.batch
repo=$(aws ecr describe-repositories --repository-names "$name" --query 'repositories[0].repositoryUri' --output text)
registry=${repo%%/*}
[[ $registry == "$AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com" ]] || exit 2
tag="$(git rev-parse --short HEAD)-$(date +%s)-$RANDOM"
export DOCKER_CONFIG="$tmp/docker"
mkdir -p "$DOCKER_CONFIG"
aws ecr get-login-password --region "$AWS_REGION" | docker login --username AWS --password-stdin "$registry"
docker build --platform linux/amd64 -f deploy/Dockerfile -t "$repo:$tag" .
docker push "$repo:$tag"
digest=$(aws ecr describe-images --repository-name "$name" --image-ids imageTag="$tag" --query 'imageDetails[0].imageDigest' --output text)
[[ $digest =~ ^sha256:[a-f0-9]{64}$ ]]
python3 deploy/render.py "$repo@$digest" > "$tmp/job.json"
job=$("${k[@]}" create -f "$tmp/job.json" -o name)
echo "$job"
if ! "${k[@]}" wait --for=condition=complete "$job" --timeout=180s; then
  "${k[@]}" describe "$job" >&2
  "${k[@]}" logs "$job" || true
  exit 1
fi
"${k[@]}" logs "$job"
