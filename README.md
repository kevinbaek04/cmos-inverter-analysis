# CMOS inverter switching point

A CMOS inverter I built in ECE 343 switched at 2.24 V. With a 5 V supply and nominally matched transistors, I expected 2.50 V. I wanted to see how closely I could reproduce the scope reading from the exported samples.

This script finds the point where `Vout = Vin`. Here’s what I got from two captures with different PMOS drive strengths.

| Inverter | Lab reading | From CSV |
| --- | ---: | ---: |
| Nominally matched | 2.24 V | 2.238 V |
| Stronger PMOS | 2.54 V | 2.542 V |

The extra digit comes from interpolation. Both estimates round to the readings in my lab notes.

## Try it

The demo uses a synthetic curve so you can run it without a scope. Python 3.9 or newer is enough for the calculation and tests.

```sh
python3 inverter.py --demo
python3 -m unittest -v
```

![The synthetic curve crosses Vout = Vin at 2.245 V](example.png)

## Use a scope capture

Export a CSV with columns named `vin,vout` in volts. The script also reads the `1 (VOLT)` and `2 (VOLT)` headers from my scope, with channel 1 as the input. It skips the instrument details above the header.

```sh
python3 inverter.py --csv sweep.csv --vdd 5
```

For a plot, install Matplotlib and append `--plot sweep.png` to either analysis command.

The scope recorded several outputs at the same input voltage. I take the median at each input level, then interpolate between the two samples where `Vout - Vin` changes sign. A negative offset means the inverter switched below half the supply voltage.

Use a slow sweep with enough samples near the transition. If your circuit has hysteresis, analyze the rising and falling sweeps separately. The script rejects curves with missing or ambiguous crossings.
