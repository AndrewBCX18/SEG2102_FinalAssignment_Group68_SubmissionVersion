# SEG2102 Group 68: Late data in MongoDB

Compares four ways of inserting late readings into MongoDB time-series collections.

## Files
- `src/methods.py`: the simulated readings and the four methods
- `src/experiments.py`: runs the speed and bucket tests
- `src/access_test.py`: runs the access control test
- `src/figures.py`: draws the figures
- `results/`: the raw results

## How to run (Windows)
1. Install Python and MongoDB 9.0.
2. Start a test database and leave the window open:
   ```
   mkdir C:\bamdata
   "C:\Program Files\MongoDB\Server\9.0\bin\mongod.exe" --dbpath C:\bamdata --port 27099 --bind_ip 127.0.0.1 --wiredTigerCacheSizeGB 1
   ```
3. In a second window, open the `src` folder and run:
   ```
   python -m pip install -r ..\requirements.txt
   python experiments.py
   python figures.py
   ```
   `experiments.py` replaces `results/runs.csv` and prints `FINISHED` at the end.
4. The access control test needs another database started with `--auth` on port 27100. Then run `python access_test.py setup` once, followed by `python access_test.py`.

## Results
`results/runs.csv` holds the speed, bucket and scan results used in the paper. They were measured on our own computer (AMD Ryzen 5 9600X, Windows 11, MongoDB 9.0.9, Python 3.15).
The access control test creates `results/access.csv` when it is run.
