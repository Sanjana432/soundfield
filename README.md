# SoundField

SoundField compares a noisy recording with its filtered output against a known reference. It displays the measured reconstruction error, waveform, spectrum, and playable WAV samples using a real NumPy signal pipeline.

## Run

Use Python 3.12.

~~~sh
python -m pip install -r requirements.txt
python app.py serve
python app.py demo --cutoff 700 --taps 63
python -m unittest -v
~~~

Open [the filter laboratory](http://127.0.0.1:8213/). The synthetic signal combines 200 Hz and 420 Hz tones. The observation adds a 1,600 Hz interferer and seeded noise. Compare 700 Hz and 120 Hz cutoffs to see the difference between filtering noise and removing part of the reference signal. Play the noisy and filtered samples at the same normalization scale.

The CLI can also analyze an aligned UTF-8 CSV with header `reference,observed` and one numeric pair per sample.

~~~sh
python app.py analyze measurement.csv --rate 8000 --cutoff 700 --taps 63
~~~

## Method

A Hamming-windowed sinc kernel provides a finite impulse response and is normalized to preserve DC. Centered convolution aligns the output with the reference. RMSE and SNR use the same interior samples before and after filtering, excluding both zero-padded edges. Spectral plots use a Hann window and show the peak magnitude per displayed bin. The sample is deterministic for a given seed. The pipeline is offline and assumes a time-aligned reference.

[Engineering walkthrough](ENGINEERING.md) covers a reproducible comparison, the expected evidence, and the model boundary.
