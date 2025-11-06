# Snake (Pygame)

A classic Snake game implemented with Python and Pygame.

## Features
- Grid-based movement and smooth ticking
- Food, scoring, and increasing speed
- Game over on wall or self collision
- Pause/resume (P) and restart (R)
 - Optional wrap-around walls mode (toggle with T)
 - High score (best) is saved locally
 - Simple sound effects (eat, game over)

## Requirements
- Python 3.8+
- Pygame

## Setup (Windows PowerShell)
```powershell
# From the project folder
python -m venv .venv
. .venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Run
python .\main.py
```

## Optional: WSL (Ubuntu)
```bash
# From the project folder under /mnt/c/...
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 main.py
```

If you encounter an issue starting the display in WSL, run it on Windows Python instead (PowerShell), or enable an X server for WSL.

## Controls
- Arrow Keys / WASD: Move
- P: Pause/Resume
- R: Restart (after game over)
- Esc: Quit
 - T: Toggle Wrap/Walls mode

## Troubleshooting (Windows)
- If `python -m venv .venv` fails, try the Python launcher:
	```powershell
	py -m venv .venv
	. .venv\Scripts\Activate.ps1
	python --version
	```
- Ensure Python 3.8+ is installed from python.org and added to PATH.
- If Pygame install fails, upgrade pip and try again:
	```powershell
	python -m pip install --upgrade pip
	pip install -r requirements.txt
	```
