"""
One-time script: Build the class → image index cache.
Run once: python build_image_index.py
Result: data/safedeckai_dataset/class_image_index.json

Optimized: pre-caches image filenames to avoid per-file os.path.exists calls.
"""
import os
import json
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_DIR = os.path.join(BASE_DIR, "data", "safedeckai_dataset")

LABEL_DIRS = [
    (os.path.join(DATASET_DIR, "labels", "json"), os.path.join(DATASET_DIR, "images")),
    (os.path.join(DATASET_DIR, "images2", "labels", "json"), os.path.join(DATASET_DIR, "images2", "images")),
]

OUTPUT_FILE = os.path.join(DATASET_DIR, "class_image_index.json")


def build():
    print("=" * 60)
    print("  SafeDeckAI — Building Class → Image Index")
    print("=" * 60)
    start = time.time()

    class_to_images: dict[str, list[str]] = {}
    total = 0

    for labels_dir, images_dir in LABEL_DIRS:
        if not os.path.exists(labels_dir):
            print(f"\n  [skip] {labels_dir} not found")
            continue

        # Pre-cache all image filenames into a set for O(1) lookups
        print(f"\n  Caching image filenames from {images_dir}...")
        image_basenames: set[str] = set()
        if os.path.exists(images_dir):
            for fname in os.listdir(images_dir):
                image_basenames.add(os.path.splitext(fname)[0])
        print(f"  Found {len(image_basenames)} images")

        label_files = [f for f in os.listdir(labels_dir) if f.endswith(".json")]
        print(f"  Scanning {len(label_files)} labels...")

        count = 0
        skipped = 0
        for filename in label_files:
            base_name = filename.replace(".json", "")

            # Handle suffixed filenames like 1000_eZguMrn.json
            if "_" in base_name and not base_name.replace("_", "").isdigit():
                clean_id = base_name.split("_")[0]
            else:
                clean_id = base_name

            # Check if image exists using cached set (O(1))
            scene_id = None
            if clean_id in image_basenames:
                scene_id = clean_id
            elif base_name in image_basenames:
                scene_id = base_name

            if not scene_id:
                skipped += 1
                continue

            filepath = os.path.join(labels_dir, filename)
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    annotations = json.load(f)
            except (json.JSONDecodeError, IOError):
                continue

            classes_in_scene = {ann.get("ObjectClassName", "") for ann in annotations}
            classes_in_scene.discard("")

            for cls_name in classes_in_scene:
                if cls_name not in class_to_images:
                    class_to_images[cls_name] = []
                if scene_id not in class_to_images[cls_name]:
                    class_to_images[cls_name].append(scene_id)

            count += 1
            if count % 5000 == 0:
                elapsed = time.time() - start
                print(f"    [{count}/{len(label_files)}] ({elapsed:.0f}s)")

        total += count
        print(f"  ✓ {count} indexed, {skipped} skipped (no image)")

    # Save
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(class_to_images, f)

    elapsed = time.time() - start
    total_mappings = sum(len(v) for v in class_to_images.values())

    print(f"\n{'=' * 60}")
    print(f"  Done in {elapsed:.1f}s")
    print(f"  Classes : {len(class_to_images)}")
    print(f"  Images  : {total}")
    print(f"  Mappings: {total_mappings}")
    print(f"  Saved to: {OUTPUT_FILE}")
    print(f"{'=' * 60}")

    # Show per-class stats
    print(f"\n  Classes with images:")
    for cls in sorted(class_to_images.keys()):
        print(f"    {cls}: {len(class_to_images[cls])} images")


if __name__ == "__main__":
    build()
