"""CNN eye state classifier (Table 2.2) - inference side."""
import cv2
import numpy as np

from ..config import EYE_MODEL_PATH, VisionConfig


def preprocess(gray_eyes: list[np.ndarray], size: int) -> np.ndarray:
    """Grayscale crops -> (N, size, size, 3) float32 in [0, 255]; the model rescales internally."""
    batch = [cv2.resize(e, (size, size), interpolation=cv2.INTER_AREA) for e in gray_eyes]
    arr = np.stack(batch).astype(np.float32)[..., None]
    return np.repeat(arr, 3, axis=-1)


class EyeStateClassifier:
    def __init__(self, model_path=EYE_MODEL_PATH, cfg: VisionConfig | None = None):
        import keras  # imported lazily: TensorFlow start-up is slow
        import tensorflow as tf

        self.size = (cfg or VisionConfig()).eye_input_size
        self.model = keras.models.load_model(model_path)
        # A compiled graph is ~14x faster than eager calls for single small batches
        self._infer = tf.function(self._call, input_signature=[
            tf.TensorSpec([None, self.size, self.size, 3], tf.float32)])

    def _call(self, x):
        return self.model(x, training=False)

    def predict_closed(self, gray_eyes: list[np.ndarray]) -> float | None:
        """Mean probability that the eyes are closed."""
        eyes = [e for e in gray_eyes if e is not None]
        if not eyes:
            return None
        probs = self._infer(preprocess(eyes, self.size)).numpy().ravel()
        return float(probs.mean())
