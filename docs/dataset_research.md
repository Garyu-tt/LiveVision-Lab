# Physical data selection and protocol failures

Research snapshot: 2026-12-19. The first pilot uses licensed recordings of
real physical experiments. It is a retrospective external-data experiment,
not a claim that LiveVision has already assembled its own physical apparatus.

## Selected dataset

[IRIS](https://huggingface.co/datasets/rasulkhanbayov/IRIS) is the benchmark of
Rasul Khanbayov, Mohamed Rayan Barhdadi, Erchin Serpedin and Hasan Kurban,
*IRIS: A Real-World Benchmark for Inverse Recovery and Identification of Physical
Dynamic Systems from Monocular Video*, ECCV 2026, pp. 366–383,
[doi:10.1007/978-3-032-37324-3_20](https://doi.org/10.1007/978-3-032-37324-3_20).
The authors release the dataset under CC-BY-NC-4.0 for noncommercial research;
their separate code repository is MIT. Keep this distinction when publishing.

The [official dataset card](https://huggingface.co/datasets/rasulkhanbayov/IRIS/raw/main/README.md)
describes 240 physical videos, eight dynamics classes, three settings per
class and ten takes per setting. The card reports 3840×2160 at 60 fps. Actual
development-file ffprobe inspection confirmed those dimensions/frame rate and
HEVC Main10 encoding. The physical parameters file supplies author-measured
setup values, not an independent sensor trace per frame.

Pinned source revision:

`d880e23bdd462f9f64e09fada43d250ac309cfa2`

Twelve files were downloaded with expected byte sizes and SHA-256 verified
against the dataset's LFS metadata: **263,659,161 bytes** total. Only
`Dropping_ball/drop_50` and `Dropping_ball/drop_150` are used. Takes 01 and 02
are development; takes 03, 06, 08 and 10 are heldout, the same index selection
for both settings, fixed before video inspection. The eight heldout source
hashes are distinct. A distinct file hash alone does not establish an
independent physical recording session.

The target is the source setting: author-specified release height **0.50 m
versus 1.50 m**. The ground-truth parameter is fixed per setting. This pilot
does not independently certify the authors' physical measurements.

## Rejected or deferred alternatives

- IRIS rotation videos are smaller, but `parameters.json` contains only camera
  distance for rotation, not measured angular velocity. A slow/fast class
  experiment is possible; claiming ground-truth angular-speed recovery would
  be unsupported.
- Individual IRIS pendulum videos are about 620 MB each, outside this pilot's
  300 MB download cap. The upstream listing gives exactly the same LFS SHA-256
  for `Pendulum/pendulum_20/02.mp4` and `03.mp4`. Duplicate auditing is required
  before using that subset. Equal file sizes elsewhere were not treated as
  proof of duplication: drop150 takes 04/05 have equal sizes but different
  hashes.
- [IBM's Double Pendulum Chaotic Dataset](https://ibm.github.io/double-pendulum-chaotic-dataset/)
  provides physical video and tracked-marker coordinates under CDLA-Sharing 1.0;
  useful for a later motion-state experiment, with licensing kept separate.
- [Physics-IQ](https://github.com/google-deepmind/physics-IQ-benchmark) provides
  real physical-object recordings; its [license](https://github.com/google-deepmind/physics-IQ-benchmark/blob/main/LICENSE)
  is Apache 2.0 for software and CC-BY 4.0 for other materials. It is a future
  qualitative-physics candidate, not an executed LiveVision result.

## Failed raw-video protocol

Development inspection disproved the assumption that the two drop-height
settings had comparable raw framing. The camera looks downward, so the ball
shrinks as it falls away. The final observed ball radius is about 30 pixels in
the 50 cm development clips versus 12–13.5 pixels in the 150 cm clips after the
same 320-pixel-wide decode. Body/clothing/background composition also differs.
Capture timestamps differ across classes. Source class and capture setup are
therefore confounded.

A classifier could recover the label from a static image without inferring
hidden release height. The raw protocol was rejected as evidence of hidden
state inference before heldout inspection. Raw late-ball-size and background
brightness baselines are retained as nuisance diagnostics. Good raw accuracy
would demonstrate a dataset shortcut, not a discovery of superhuman perception.

The first orange-color tracker also picked up distant orange-like noise in
one development clip, producing spurious radius spikes. A spatial compactness
filter was added using development data only. This is documented as detector
failure and correction, not concealed by discarding a hard test example.

## Frozen exploratory followup

IRIS-P01 converts measured ball radii into a short, centered silhouette
sequence. This representation preserves observed contraction/rebound, removes
background and ball texture, and sets every first-frame radius to the same
38 pixels. The first-frame equality was verified byte-for-byte across all eight
heldout stimuli. These are **derived physical observations**, not raw video
frames and not a simulated physical experiment.

The sequence begins at the first descent below 1.15 times the observed late
radius. Late frames supply an offline scale reference; this is not a causal
streaming predictor. Sixteen samples at 60 fps span 250 ms. The classical predictor
fits initial log-radius contraction over the first four displayed samples.
The threshold is the midpoint between class means measured on the four
development clips; fixed probabilities 0.25/0.75 are deliberately labeled
uncalibrated. Frozen-motion, frame-order, static and background controls test
which information the pipeline uses.

The frozen protocol records dataset revision, preprocessing source hash,
configuration hash and a commitment to the randomized label mapping before
any heldout-media decode. Ground truth is stored separately from opaque trial
IDs and image files. This is procedural blinding within one OS account, not
an impenetrable access-control boundary. Native assistant and local-model
predictions must be saved and hashed before labels are revealed.

Two preparations initially failed while writing a static-control image to a
missing output directory. The main contact sheets and arrays already existed.
The directory was created and the identical frozen preprocessing was repeated;
recovery required bit-identical canonical arrays and is recorded in
`recovery_log.json`. No threshold or heldout selection changed.

## What this pilot cannot establish

There are eight heldout source clips, not 128 independent frames. All resolution,
frame-rate, codec and repeated-model variants of a clip remain one experimental
unit. Only two capture setups are represented, each associated with one class;
there is no independent-session generalization estimate. A trial-level exact
binomial result must state its independence assumption. Cluster inference with
only two confounded setups is not persuasive. There are no human-observer
measurements yet, and a public dataset may have entered model pretraining.

The next confirmatory dataset needs new owner-authorized recordings: randomized
heights within each session, identical camera/ball/background/lighting, a scale
reference, withheld release phase, independent outcome logging, and several
separate capture sessions. Models and humans should receive identical blind
stimuli. The first pilot can reveal processing failures and candidate signals;
it cannot establish a superhuman result.
