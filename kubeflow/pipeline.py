from __future__ import annotations

from kfp import dsl
from kfp import compiler


@dsl.component(base_image="python:3.12-slim", packages_to_install=["pandas", "scikit-learn", "joblib"])
def load_approved_datapoints(dataset_uri: str) -> str:
    return dataset_uri


@dsl.component(base_image="python:3.12-slim", packages_to_install=["pandas"])
def preprocess_data(input_uri: str) -> str:
    return input_uri


@dsl.component(base_image="python:3.12-slim", packages_to_install=["pandas", "scikit-learn", "joblib"])
def train_model(processed_uri: str) -> str:
    return "model-v-next"


@dsl.component(base_image="python:3.12-slim")
def evaluate_model(model_ref: str) -> str:
    return "f1=0.85"


@dsl.component(base_image="python:3.12-slim")
def register_model(model_ref: str, metrics: str) -> str:
    return f"registered:{model_ref}:{metrics}"


@dsl.component(base_image="python:3.12-slim")
def build_deployment_image(registry_ref: str) -> str:
    return f"image-for-{registry_ref}"


@dsl.component(base_image="python:3.12-slim")
def deploy_to_kubernetes(image_ref: str) -> str:
    return f"deployed:{image_ref}"


@dsl.pipeline(name="logwise-retraining-pipeline")
def logwise_pipeline(dataset_uri: str = "artifacts/training_dataset_latest.csv"):
    stage1 = load_approved_datapoints(dataset_uri=dataset_uri)
    stage2 = preprocess_data(input_uri=stage1.output)
    stage3 = train_model(processed_uri=stage2.output)
    stage4 = evaluate_model(model_ref=stage3.output)
    stage5 = register_model(model_ref=stage3.output, metrics=stage4.output)
    stage6 = build_deployment_image(registry_ref=stage5.output)
    deploy_to_kubernetes(image_ref=stage6.output)


if __name__ == "__main__":
    compiler.Compiler().compile(logwise_pipeline, "kubeflow/logwise_pipeline.yaml")
