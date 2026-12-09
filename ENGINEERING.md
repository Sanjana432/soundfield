# Engineering walkthrough

## Reproduce the comparison

Use the [README setup](README.md) to start the bundled demo and run the checks.

Compare the same synthetic stream at 700 Hz and 120 Hz. Listen to the exported waveform and inspect the annotated spectra.

## Verify the result

The 700 Hz fixture improves SNR from 1.85 to 17.84 dB. The 120 Hz choice reduces it to 1.80 dB by removing reference signal energy.

## Explain the tradeoff

The demo has a clean reference, which ordinary recordings seldom provide. A production denoiser would need a separate perceptual or task-specific evaluation.
