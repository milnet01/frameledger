# Vestige's run files

Copied unchanged from `tests/fixtures/perf_compare/` of
[Vestige](https://github.com/milnet01/Vestige), at commit `5844ab4`, with
Vestige's agreement (2026-12-23). `tests/test_real_runs.py` pins what
frameledger answers for them.

- `old_1.csv` to `old_3.csv` are 40-frame slices of real
  `meadow-flythrough` runs on an RX 6600, taken 2026-11-13, as
  `baseline.txt` says.
- `same_*.csv` and `slower_*.csv` are Vestige's own fixtures for a
  compare that passes and one that fails. Vestige does not say how it
  made them. Do not call them unedited runs: the `slower` files repeat
  the `same` files' machine readings and start times.

Their licence:

```text
MIT License

Copyright (c) 2026 Anthony Schemel

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE AUTHORS OR COPYRIGHT
HOLDERS OF THE SOFTWARE.
```
