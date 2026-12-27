# Synthetic speech

[Chatterbox](https://github.com/resemble-ai/chatterbox/blob/cc812d31d4a9b05452a1b906b086f5417a4cbd4a/README.md) is retired. It receives no support or updates. The [package metadata](https://github.com/resemble-ai/chatterbox/blob/cc812d31d4a9b05452a1b906b086f5417a4cbd4a/pyproject.toml) lists version 0.1.7. The MIT license covers the code. A provider can still charge for inference.

## Language and hardware

For German narration, use Chatterbox Multilingual with `language_id="de"`. For CPU inference, set `device="cpu"`. No graphics card is required.

For CUDA or Apple MPS, check that the PyTorch build, checkpoint and hardware work together. The [Multilingual loader](https://github.com/resemble-ai/chatterbox/blob/cc812d31d4a9b05452a1b906b086f5417a4cbd4a/src/chatterbox/mtl_tts.py) falls back to CPU when MPS is unavailable. Check memory for the chosen checkpoint and device. There is no universal VRAM minimum.

## Reproducible narration

The loader requests weights from `revision="main"`. Those weights can change even when the source commit stays fixed. To reproduce a run, pin the model checkpoint to a specific revision separately from the code.
