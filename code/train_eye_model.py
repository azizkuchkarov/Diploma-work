"""Train the MobileNetV2 eye state classifier on the MRL Eye Dataset (Section 2.4, Table 2.2).

MRL file names look like s0001_00001_0_0_0_0_0_01.png:
subject, image id, gender, glasses, eye state (0 closed / 1 open), reflections, lighting, sensor.
The split is done by subject so the test set contains only people unseen during training.

Usage:
    python train_eye_model.py --tag baseline
    python train_eye_model.py --tag improved --strong-aug --dropout 0.5 --label-smoothing 0.1 \
        --fine-layers 30 --fine-lr 5e-5 --epochs-fine 8 --patience 2
The chosen model is then copied to models/eye_cnn.keras.
"""
import argparse
import json
import random
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import tensorflow as tf
import keras
from keras import layers
from sklearn.metrics import (accuracy_score, classification_report, confusion_matrix,
                             f1_score, precision_score, recall_score, roc_auc_score)

from dms.config import EYE_MODEL_PATH, RESULTS_DIR, VisionConfig

SIZE = VisionConfig().eye_input_size
SEED = 42


def list_samples(data_dir: Path):
    samples = []
    for p in data_dir.rglob("*.png"):
        parts = p.stem.split("_")
        if len(parts) < 8:
            continue
        subject, eye_state = parts[0], int(parts[4])
        samples.append((str(p), 1 - eye_state, subject))  # label 1 = closed
    return samples


def split_by_subject(samples, n_val=5, n_test=7):
    subjects = sorted({s for _, _, s in samples})
    rnd = random.Random(SEED)
    rnd.shuffle(subjects)
    test, val, train = set(subjects[:n_test]), set(subjects[n_test:n_test + n_val]), set(subjects[n_test + n_val:])
    pick = lambda group: [(p, y) for p, y, s in samples if s in group]
    return pick(train), pick(val), pick(test), {"train": sorted(train), "val": sorted(val), "test": sorted(test)}


def make_dataset(items, training: bool, batch=128):
    paths = [p for p, _ in items]
    labels = np.array([y for _, y in items], dtype=np.float32)

    def load(path, label):
        img = tf.io.decode_png(tf.io.read_file(path), channels=1)
        img = tf.image.resize(img, (SIZE, SIZE), method="area")
        return tf.cast(tf.round(img), tf.uint8), label

    ds = tf.data.Dataset.from_tensor_slices((paths, labels)).map(load, num_parallel_calls=tf.data.AUTOTUNE).cache()
    if training:
        ds = ds.shuffle(20000, seed=SEED)
    to_rgb = lambda img, y: (tf.repeat(tf.cast(img, tf.float32), 3, axis=-1), y)
    return ds.map(to_rgb, num_parallel_calls=tf.data.AUTOTUNE).batch(batch).prefetch(tf.data.AUTOTUNE)


def build_model(dropout=0.3, strong_aug=False):
    inputs = keras.Input((SIZE, SIZE, 3))
    aug_layers = [
        layers.RandomBrightness(0.3, value_range=(0, 255)),
        layers.RandomContrast(0.3),
        layers.RandomRotation(0.05),
        layers.RandomZoom(0.1),
    ]
    if strong_aug:
        aug_layers.append(layers.RandomTranslation(0.1, 0.1))
    aug = keras.Sequential(aug_layers, name="augmentation")
    x = aug(inputs)
    x = layers.Rescaling(1 / 127.5, offset=-1)(x)  # MobileNetV2 expects [-1, 1]
    if strong_aug:
        x = layers.GaussianNoise(0.06)(x)  # ~8 grey levels; active only during training
    base = keras.applications.MobileNetV2(input_shape=(SIZE, SIZE, 3), alpha=0.35,
                                          include_top=False, weights="imagenet")
    base.trainable = False
    x = base(x, training=False)
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dropout(dropout)(x)
    outputs = layers.Dense(1, activation="sigmoid")(x)
    return keras.Model(inputs, outputs, name="eye_state_mobilenetv2"), base


def plot_history(histories, out: Path):
    acc = sum((h.history["accuracy"] for h in histories), [])
    val_acc = sum((h.history["val_accuracy"] for h in histories), [])
    loss = sum((h.history["loss"] for h in histories), [])
    val_loss = sum((h.history["val_loss"] for h in histories), [])
    epochs = range(1, len(acc) + 1)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for ax, (a, b, name) in zip(axes, [(acc, val_acc, "Accuracy"), (loss, val_loss, "Loss")]):
        ax.plot(epochs, a, "o-", label="Training")
        ax.plot(epochs, b, "s-", label="Validation")
        ax.axvline(len(histories[0].history["accuracy"]) + 0.5, color="gray", ls="--", lw=1)
        ax.set_xlabel("Epoch"); ax.set_ylabel(name); ax.set_title(name); ax.grid(alpha=0.3); ax.legend()
    fig.tight_layout(); fig.savefig(out, dpi=200); plt.close(fig)


def plot_confusion(cm, out: Path):
    fig, ax = plt.subplots(figsize=(4.5, 4))
    ax.imshow(cm, cmap="Blues")
    names = ["Open", "Closed"]
    ax.set_xticks([0, 1], names); ax.set_yticks([0, 1], names)
    ax.set_xlabel("Predicted"); ax.set_ylabel("Actual")
    for i in range(2):
        for j in range(2):
            ax.text(j, i, f"{cm[i, j]}", ha="center", va="center",
                    color="white" if cm[i, j] > cm.max() / 2 else "black", fontsize=12)
    ax.set_title("Confusion matrix (test set)")
    fig.tight_layout(); fig.savefig(out, dpi=200); plt.close(fig)


def plot_samples(items, out: Path, n=8):
    rnd = random.Random(SEED)
    opened = rnd.sample([p for p, y in items if y == 0], n)
    closed = rnd.sample([p for p, y in items if y == 1], n)
    fig, axes = plt.subplots(2, n, figsize=(n * 1.3, 3))
    for row, (paths, name) in enumerate([(opened, "Open"), (closed, "Closed")]):
        for ax, p in zip(axes[row], paths):
            ax.imshow(plt.imread(p), cmap="gray"); ax.axis("off")
        axes[row][0].set_title(name, loc="left", fontsize=10)
    fig.tight_layout(); fig.savefig(out, dpi=200); plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/mrl_download/mrlEyes_2018_01")
    ap.add_argument("--epochs-head", type=int, default=4)
    ap.add_argument("--epochs-fine", type=int, default=4)
    ap.add_argument("--tag", default="baseline", help="experiment name; results go to results/<tag>/")
    ap.add_argument("--dropout", type=float, default=0.3)
    ap.add_argument("--strong-aug", action="store_true", help="add translation and Gaussian noise")
    ap.add_argument("--label-smoothing", type=float, default=0.0)
    ap.add_argument("--fine-layers", type=int, default=40, help="number of top base layers to fine-tune")
    ap.add_argument("--fine-lr", type=float, default=1e-4)
    ap.add_argument("--patience", type=int, default=0, help="early stopping patience on val_loss (0 = off)")
    args = ap.parse_args()
    out_dir = RESULTS_DIR / args.tag
    model_path = EYE_MODEL_PATH.with_name(f"eye_cnn_{args.tag}.keras")

    keras.utils.set_random_seed(SEED)
    out_dir.mkdir(parents=True, exist_ok=True)
    EYE_MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)

    samples = list_samples(Path(args.data))
    train, val, test, subjects = split_by_subject(samples)
    stats = {name: {"images": len(s), "closed": sum(y for _, y in s), "open": sum(1 - y for _, y in s),
                    "subjects": len(subjects[name])}
             for name, s in [("train", train), ("val", val), ("test", test)]}
    print(json.dumps(stats, indent=2))
    (out_dir / "dataset_split.json").write_text(json.dumps({"stats": stats, "subjects": subjects}, indent=2))
    plot_samples(train, out_dir / "mrl_samples.png")

    ds_train, ds_val, ds_test = make_dataset(train, True), make_dataset(val, False), make_dataset(test, False)
    model, base = build_model(args.dropout, args.strong_aug)
    loss = keras.losses.BinaryCrossentropy(label_smoothing=args.label_smoothing)
    model.summary()

    # Stage 1: train only the new head
    model.compile(optimizer=keras.optimizers.Adam(1e-3), loss=loss, metrics=["accuracy"])
    t0 = time.time()
    h1 = model.fit(ds_train, validation_data=ds_val, epochs=args.epochs_head)

    # Stage 2: fine-tune the upper part of the base network
    base.trainable = True
    for layer in base.layers[:-args.fine_layers]:
        layer.trainable = False
    for layer in base.layers:
        if isinstance(layer, layers.BatchNormalization):
            layer.trainable = False
    model.compile(optimizer=keras.optimizers.Adam(args.fine_lr), loss=loss, metrics=["accuracy"])
    callbacks = [keras.callbacks.ModelCheckpoint(str(model_path), monitor="val_accuracy", save_best_only=True)]
    if args.patience:
        callbacks.append(keras.callbacks.EarlyStopping(monitor="val_loss", patience=args.patience))
    h2 = model.fit(ds_train, validation_data=ds_val, epochs=args.epochs_fine, callbacks=callbacks)
    train_time = time.time() - t0
    plot_history([h1, h2], out_dir / "training_history.png")

    model = keras.models.load_model(model_path)
    y_true = np.array([y for _, y in test])
    y_prob = model.predict(ds_test).ravel()
    y_pred = (y_prob > 0.5).astype(int)
    cm = confusion_matrix(y_true, y_pred)
    plot_confusion(cm, out_dir / "confusion_matrix.png")

    # Inference latency for a batch of two eyes, as in the real-time loop
    x = np.random.default_rng(SEED).uniform(0, 255, (2, SIZE, SIZE, 3)).astype(np.float32)
    infer = tf.function(lambda t: model(t, training=False))
    for _ in range(10):
        infer(x)
    t = time.perf_counter()
    for _ in range(200):
        infer(x)
    latency_ms = (time.perf_counter() - t) / 200 * 1000

    metrics = {
        "config": vars(args),
        "best_val_accuracy": max(h2.history["val_accuracy"]),
        "accuracy": accuracy_score(y_true, y_pred),
        "precision_closed": precision_score(y_true, y_pred),
        "recall_closed": recall_score(y_true, y_pred),
        "f1_closed": f1_score(y_true, y_pred),
        "roc_auc": roc_auc_score(y_true, y_prob),
        "confusion_matrix": cm.tolist(),
        "params_total": int(model.count_params()),
        "train_time_s": round(train_time, 1),
        "inference_ms_two_eyes": round(latency_ms, 2),
        "model_size_mb": round(model_path.stat().st_size / 1e6, 2),
        "report": classification_report(y_true, y_pred, target_names=["open", "closed"], digits=4),
    }
    print(metrics["report"])
    print(json.dumps({k: v for k, v in metrics.items() if k != "report"}, indent=2, default=float))
    (out_dir / "eye_model_metrics.json").write_text(json.dumps(metrics, indent=2, default=float))


if __name__ == "__main__":
    main()
