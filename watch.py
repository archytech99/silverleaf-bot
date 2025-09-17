from watchgod import run_process
import os

def run_bot():
    os.system("python silverleaf-bot2.py")

if __name__ == "__main__":
    run_process(".", run_bot)
