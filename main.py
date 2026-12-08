"""Entry point: python main.py [scenario.json]

The scenario is chosen from the interface (button 'Cargar' / key L); an optional path given
on the command line is loaded at start. There is no fixed input path.
"""

from gui.app import main

if __name__ == "__main__":
    main()
