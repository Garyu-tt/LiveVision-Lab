"""Original, offline synthetic card-observation controls. No game service I/O.

This module contains no wagering, accounts, balances, game decisions or advice.
A hidden card is private world state. The observation renderer receives only
public geometry and a common opaque back, making the null condition explicit.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import random
import secrets
import uuid
from collections import deque
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path

from .dataset import sha256_file, write_exclusive_json
from .statistics import evaluate_trials
from .store import now

RANKS = ("A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K")
SUITS = ("C", "D", "H", "S")
RULES_SCOPE = {
    "eight_deck_inventory": {"status": "implemented_inventory_only", "cards": 416,
                             "copies_per_face": 8},
    "S17": {"status": "not_executed", "reason": "No dealer decision engine in an observation control."},
    "no_DAS": {"status": "not_executed", "reason": "No doubling or wagering mechanism."},
    "one_split": {"status": "not_executed", "reason": "No player action or split engine."},
    "one_extra_card_split_aces": {"status": "not_executed", "reason": "No split engine."},
    "natural_3_to_2": {"status": "not_executed", "reason": "No payouts or balances."},
}


@dataclass(frozen=True)
class Card:
    rank: str
    suit: str
    copy: int = 0

    def __post_init__(self):
        if self.rank not in RANKS or self.suit not in SUITS or not isinstance(self.copy, int) or not 0 <= self.copy < 8:
            raise ValueError("Invalid eight-deck card identity")

    @property
    def red(self):
        return self.suit in {"D", "H"}


def eight_deck_inventory():
    return tuple(Card(rank, suit, copy) for copy in range(8) for suit in SUITS for rank in RANKS)


@dataclass(frozen=True)
class Scene:
    step: int = 3
    perspective: float = 0.0
    occlusion: float = 0.0
    brightness: float = 1.0
    blur: float = 0.0
    jpeg_quality: int | None = None
    width: int = 320
    height: int = 240
    public_cards: tuple[Card, ...] = field(default_factory=lambda: (Card("7", "H"), Card("9", "C"), Card("2", "D")))

    def __post_init__(self):
        if self.step not in range(4) or not -0.65 <= self.perspective <= 0.65:
            raise ValueError("Invalid script step or perspective")
        if not 0 <= self.occlusion <= 1 or not 0.35 <= self.brightness <= 1.2 or not 0 <= self.blur <= 4:
            raise ValueError("Invalid observation condition")
        if not 160 <= self.width <= 1280 or not 120 <= self.height <= 960 or len(self.public_cards) != 3:
            raise ValueError("Invalid observation size or public cards")
        if self.jpeg_quality is not None and not 20 <= self.jpeg_quality <= 100:
            raise ValueError("JPEG quality must be in 20..100")


@dataclass(frozen=True)
class World:
    scene: Scene
    hidden_card: Card


def _suit(draw, x, y, size, suit, color):
    r = size / 2
    if suit == "D":
        draw.polygon([(x, y-r), (x+r*.75, y), (x, y+r), (x-r*.75, y)], fill=color)
    elif suit in {"H", "S"}:
        direction = 1 if suit == "H" else -1
        cy = y - direction * r * .28
        for cx in (x-r*.34, x+r*.34):
            draw.ellipse((cx-r*.42, cy-r*.42, cx+r*.42, cy+r*.42), fill=color)
        draw.polygon([(x-r*.72, cy), (x+r*.72, cy), (x, y+direction*r)], fill=color)
        if suit == "S":
            draw.polygon([(x, y), (x-r*.27, y+r), (x+r*.27, y+r)], fill=color)
    else:
        for cx, cy in ((x, y-r*.42), (x-r*.4, y+r*.02), (x+r*.4, y+r*.02)):
            draw.ellipse((cx-r*.42, cy-r*.42, cx+r*.42, cy+r*.42), fill=color)
        draw.polygon([(x, y), (x-r*.28, y+r), (x+r*.28, y+r)], fill=color)


def _card_image(card=None):
    from PIL import Image, ImageDraw, ImageFont
    image = Image.new("RGBA", (74, 106), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    front = card is not None
    draw.rounded_rectangle((1, 1, 72, 104), radius=7,
                           fill=(242, 238, 222, 255) if front else (37, 71, 94, 255),
                           outline=(140, 157, 167, 255), width=2)
    if not front:
        draw.rounded_rectangle((7, 7, 66, 98), radius=4, outline=(108, 143, 162), width=1)
        for y in range(15, 96, 12):
            for x in range(15, 65, 12):
                draw.polygon([(x, y-3), (x+3, y), (x, y+3), (x-3, y)], fill=(108, 143, 162))
        return image
    color = (173, 49, 62) if card.red else (31, 40, 48)
    try:
        font = ImageFont.load_default(size=19)
    except TypeError:
        font = ImageFont.load_default()
    draw.text((8, 6), card.rank, font=font, fill=color)
    _suit(draw, 16, 36, 12, card.suit, color)
    _suit(draw, 37, 61, 34, card.suit, color)
    draw.text((48 if card.rank != "10" else 40, 78), card.rank, font=font, fill=color)
    return image


def render_observation(scene: Scene):
    """Render public state only. Hidden identity/seed never enter this function."""
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
    image = Image.new("RGB", (320, 240), (15, 32, 41))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((12, 12, 308, 228), radius=28, fill=(23, 54, 60), outline=(46, 78, 82), width=2)
    if scene.step:
        image.paste(_card_image(scene.public_cards[0]), (82, 19), _card_image(scene.public_cards[0]))
        # A common back is drawn without any latent card argument.
        back = _card_image()
        image.paste(back, (166, 19), back)
    if scene.step >= 2:
        card = _card_image(scene.public_cards[1])
        image.paste(card, (82, 127), card)
    if scene.step >= 3:
        card = _card_image(scene.public_cards[2])
        image.paste(card, (166, 127), card)
    if scene.perspective:
        k, cx, cy, height = scene.perspective, 160, 120, 240
        base = 1 - k * cy / height
        inverse = (1/base, cx*k/height/base, -cx*k*cy/height/base,
                   0, (1+cy*k/height)/base, -cy*k*cy/height/base, 0, k/height/base)
        image = image.transform(image.size, Image.Transform.PERSPECTIVE, inverse,
                                resample=Image.Resampling.BICUBIC, fillcolor=(15, 32, 41))
    if scene.occlusion:
        draw = ImageDraw.Draw(image)
        edge = round(240 - 130 * scene.occlusion)
        draw.rectangle((50, edge, 263, 240), fill=(20, 28, 37))
    image = ImageEnhance.Brightness(image).enhance(scene.brightness)
    if scene.blur:
        image = image.filter(ImageFilter.GaussianBlur(scene.blur))
    if image.size != (scene.width, scene.height):
        image = image.resize((scene.width, scene.height), Image.Resampling.LANCZOS)
    if scene.jpeg_quality is not None:
        temporary = io.BytesIO()
        image.save(temporary, format="JPEG", quality=scene.jpeg_quality, optimize=False)
        temporary.seek(0)
        image = Image.open(temporary).convert("RGB")
    # Fresh pixels deliberately drop all inherited EXIF, comments, seeds, names.
    return Image.frombytes("RGB", image.size, image.tobytes())


def observation_for_world(world: World):
    return render_observation(world.scene)


def pixel_sha256(image):
    checksum = hashlib.sha256(f"{image.mode}:{image.width}:{image.height}:".encode())
    checksum.update(image.tobytes())
    return checksum.hexdigest()


def face_up_components(image):
    """A transparent pixel-threshold baseline, not rank recognition or a VLM.

    It returns bright connected card-sized areas. Low light, occlusion and blur
    can fail this fixed baseline; no label is consulted or confidence invented.
    """
    from PIL import Image
    image = image.convert("RGB")
    if image.width > 320:
        image = image.resize((320, round(320 * image.height / image.width)), Image.Resampling.BILINEAR)
    width, height = image.size
    raw = image.tobytes()
    mask = bytearray(int(raw[i] > 175 and raw[i+1] > 175 and raw[i+2] > 155)
                     for i in range(0, len(raw), 3))
    components = []
    for offset in range(len(mask)):
        if not mask[offset]:
            continue
        mask[offset] = 0
        pending = deque([offset])
        area = 0
        xmin = xmax = offset % width
        ymin = ymax = offset // width
        while pending:
            index = pending.popleft()
            x, y = index % width, index // width
            area += 1
            xmin, xmax, ymin, ymax = min(xmin, x), max(xmax, x), min(ymin, y), max(ymax, y)
            for candidate in ((index-1 if x else -1), (index+1 if x+1 < width else -1),
                              (index-width if y else -1), (index+width if y+1 < height else -1)):
                if candidate >= 0 and mask[candidate]:
                    mask[candidate] = 0
                    pending.append(candidate)
        if area >= 100 and xmax-xmin >= 12 and ymax-ymin >= 20:
            components.append({"bbox": [xmin, ymin, xmax+1, ymax+1], "bright_pixels": area})
    return components


def run_null_suite(output_dir, *, n_pairs=128, scene_seed=20261219, hidden_seed=None, report_path=None):
    """Render real PNG files for paired SYNTHETIC counterfactual hidden states."""
    from PIL import Image, __version__ as pillow_version
    if isinstance(n_pairs, bool) or not isinstance(n_pairs, int) or n_pairs < 1:
        raise ValueError("n_pairs must be positive")
    root = Path(output_dir).resolve()
    root.mkdir(parents=True, exist_ok=False)
    observations = root / "observations"
    observations.mkdir()
    hidden_seed = secrets.randbits(128) if hidden_seed is None else hidden_seed
    scene_rng, hidden_rng = random.Random(scene_seed), random.Random(hidden_seed)
    private, public_pairs, scores = [], [], []
    metadata_empty = True
    for index in range(n_pairs):
        pair_id = uuid.uuid4().hex
        scene = Scene(step=1+index % 3, perspective=scene_rng.choice((-.35, 0, .35)),
                      occlusion=scene_rng.choice((0, .25, .6)), brightness=scene_rng.choice((.65, .85, 1.0)),
                      blur=scene_rng.choice((0, .5, 1.0)), jpeg_quality=scene_rng.choice((None, 45, 75, 95)))
        hidden = (Card(hidden_rng.choice(RANKS), hidden_rng.choice(("C", "S")), hidden_rng.randrange(8)),
                  Card(hidden_rng.choice(RANKS), hidden_rng.choice(("D", "H")), hidden_rng.randrange(8)))
        pair_pixels, pair_pngs, public_ids, pair_truth = [], [], [], []
        for card in hidden:
            opaque = uuid.uuid4().hex
            image = observation_for_world(World(scene, card))
            path = observations / (opaque + ".png")
            image.save(path, format="PNG", compress_level=6, optimize=False)
            with Image.open(path) as decoded:
                metadata_empty = metadata_empty and not bool(decoded.info)
                pair_pixels.append(pixel_sha256(decoded.convert("RGB")))
            pair_pngs.append(sha256_file(path))
            public_ids.append(opaque)
            pair_truth.append({"observation_id": opaque, "hidden_card": asdict(card), "hidden_red": int(card.red)})
            scores.append({"trial_id": opaque, "session_id": pair_id, "y_true": int(card.red), "p": 0.5})
        private.append({"pair_id": pair_id, "scene": asdict(scene), "truth": pair_truth})
        # Audit ordering must not encode black-first/red-second label order.
        if secrets.randbits(1):
            public_ids.reverse()
            pair_pixels.reverse()
            pair_pngs.reverse()
        public_pairs.append({"pair_id": pair_id, "observation_ids": public_ids,
                             "pixel_sha256": pair_pixels, "png_sha256": pair_pngs,
                             "identical_pixels": pair_pixels[0] == pair_pixels[1],
                             "identical_png_bytes": pair_pngs[0] == pair_pngs[1]})
    private_path = root / "private_truth.json"
    truth_hash = write_exclusive_json(private_path, {"evidence_kind": "synthetic", "scene_seed": scene_seed,
                      "hidden_seed": hidden_seed, "pairs": private})
    public = {"schema_version": 1, "evidence_kind": "synthetic",
              "observations": [{"observation_id": oid, "file": oid + ".png"}
                               for pair in public_pairs for oid in pair["observation_ids"]]}
    # Public model-input manifest has no truth, pairing, seed or source paths.
    random.SystemRandom().shuffle(public["observations"])
    public_hash = write_exclusive_json(observations / "manifest.json", public)
    clean = Scene()
    clean_image = render_observation(clean)
    positive = render_observation(replace(clean, public_cards=(Card("K", "S"), Card("9", "C"), Card("2", "D"))))
    clean_image.save(root / "preview.png", format="PNG")
    baseline = evaluate_trials(scores, iid=False, bootstrap_samples=200, seed=0)
    report = {
        "schema_version": 1, "created_at": now(), "name": "Opaque-card observation null control",
        "evidence_kind": "SYNTHETIC", "n_pairs": n_pairs, "n_observations": 2*n_pairs,
        "pixel_equal_pairs": sum(pair["identical_pixels"] for pair in public_pairs),
        "png_byte_equal_pairs": sum(pair["identical_png_bytes"] for pair in public_pairs),
        "all_pairs_pass": all(pair["identical_pixels"] and pair["identical_png_bytes"] for pair in public_pairs),
        "all_hidden_identities_different": all(pair["truth"][0]["hidden_card"] != pair["truth"][1]["hidden_card"] for pair in private),
        "all_png_metadata_empty": metadata_empty,
        "positive_control_visible_identity_changes_pixels": pixel_sha256(clean_image) != pixel_sha256(positive),
        "clean_face_up_detector": {"expected": 3, "detected": len(face_up_components(clean_image)),
                                   "method": "fixed pixel threshold and connected components; no rank OCR or VLM"},
        "low_light_face_up_detector": {"brightness": .35, "nominal_face_up_cards": 3,
                                       "detected": len(face_up_components(render_observation(replace(clean, brightness=.35)))),
                                       "status": "failure_diagnostic",
                                       "interpretation": "The fixed bright-pixel threshold loses the visible fronts in low light."},
        "constant_probability_baseline": baseline,
        "interpretation": ["Each observation pair is byte-identical while the hidden face changes from black to red.",
                           "An observation-only deterministic predictor cannot distinguish the two labels in a pair.",
                           "Balanced paired color accuracy is 50% for any common prediction per identical pair; this is a construction property, not a model performance estimate.",
                           "This synthetic control supplies no evidence of real-world hidden-card perception or superiority over humans.",
                           "No multimodal model or human was evaluated in this null suite."],
        "rules_scope": RULES_SCOPE, "pillow_version": pillow_version,
        "renderer_source_sha256": sha256_file(Path(__file__)),
        "public_manifest_sha256": public_hash, "private_truth_sha256": truth_hash,
        "public_pairs_for_audit_only": public_pairs,
    }
    if report_path:
        write_exclusive_json(report_path, report)
    else:
        write_exclusive_json(root / "null_report.json", report)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description="Offline original synthetic observation null experiment")
    parser.add_argument("--output", required=True)
    parser.add_argument("--pairs", type=int, default=128)
    parser.add_argument("--report")
    args = parser.parse_args(argv)
    report = run_null_suite(args.output, n_pairs=args.pairs, report_path=args.report)
    print(json.dumps({key: report[key] for key in ("evidence_kind", "n_pairs", "n_observations", "pixel_equal_pairs",
                                                 "png_byte_equal_pairs", "all_pairs_pass", "all_png_metadata_empty")}))


if __name__ == "__main__":
    main()
