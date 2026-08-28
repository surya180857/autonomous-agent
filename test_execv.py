import socket
import os
import sys
import time

def main():
    if len(sys.argv) > 1 and sys.argv[1] == "restarted":
        print("Successfully restarted!")
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            s.bind(('0.0.0.0', 8089))
            print("Successfully bound to port 8089 after restart!")
        except Exception as e:
            print(f"Failed to bind after restart: {e}")
        return

    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(('0.0.0.0', 8089))
    s.listen(1)
    print("Bound to 8089, executing os.execv...")
    time.sleep(1)
    os.execv(sys.executable, ['python3', 'test_execv.py', 'restarted'])

if __name__ == "__main__":
    main()
