
"""Registry-driven ONNX model adapters.

The registry is imported lazily so importing one adapter does not create a
pipeline/modules circular import during test collection.
"""

__all__ = ["build_registry", "model_summary"]


def __getattr__(name):
    if name in __all__:
        from .registry import build_registry, model_summary

        return {"build_registry": build_registry, "model_summary": model_summary}[name]
    raise AttributeError(name)
