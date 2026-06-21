import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from server.app import app as application

if __name__ == "__main__":
    application.run()
