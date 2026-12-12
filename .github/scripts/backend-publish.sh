#!/usr/bin/env bash

set -euo pipefail

existing_digest=$(aws ecr batch-get-image \
  --repository-name "$ECR_REPOSITORY" \
  --image-ids "imageTag=$IMAGE_TAG" \
  --query 'images[0].imageId.imageDigest' \
  --output text)

image="$ECR_REGISTRY/$ECR_REPOSITORY:$IMAGE_TAG"

if [[ "$existing_digest" == "None" || -z "$existing_digest" ]]; then
  docker build \
    --platform linux/amd64 \
    -f backend/Dockerfile.lambda \
    -t "$image" \
    backend

  docker push "$image"
else
  echo "Image already exists: $image"
fi

digest=$(aws ecr batch-get-image \
  --repository-name "$ECR_REPOSITORY" \
  --image-ids "imageTag=$IMAGE_TAG" \
  --query 'images[0].imageId.imageDigest' \
  --output text)

if [[ "$digest" != sha256:* ]]; then
  echo "Could not verify ECR image digest" >&2
  exit 1
fi

echo "Published image: $ECR_REGISTRY/$ECR_REPOSITORY@$digest"

{
  echo "commit_sha=$IMAGE_TAG"
  echo "image_digest=$digest"
} >> "$GITHUB_OUTPUT"

{
  echo "## Backend Image Published"
  echo ""
  echo "- Commit SHA: \`$IMAGE_TAG\`"
  echo "- Image Digest: \`$digest\`"
  echo "- Image URI: \`$image\`"
} >> "$GITHUB_STEP_SUMMARY"