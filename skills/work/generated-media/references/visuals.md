# Images and video

[Open Generative AI v2.1.0](https://github.com/Anil-matcha/Open-Generative-AI/blob/4797635dc2a28eea62def926a0c6c53eafc509fa/README.md#-local-model-inference-desktop-app-only) licenses its code under MIT. Local inference needs the desktop app. Local models run without a MuAPI key.

## Local images

The desktop app bundles stable-diffusion.cpp. Check that the machine has the downloaded weights for SD 1.5, SDXL or Z-Image. Select the local model in the app.

## Local video

Check for a separate Wan2GP installation on a machine with a CUDA or ROCm GPU. Check memory for the chosen model and resolution. The estimate of about 8 GB of VRAM applies only to Wan 2.1 1.3B at 480p.

## Hosted generation

The web app and hosted models in the desktop app use a MuAPI key. The MIT license does not cover metered inference. Before quoting a cost, check [MuAPI pricing](https://muapi.ai/pricing) for the selected model and billing unit. Include the number of images or the duration of each clip as the rate requires. Wait for budget approval before sending a metered request.
