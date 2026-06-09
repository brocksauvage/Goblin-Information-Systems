import httpx
from pathlib import Path
import time

def main():

    missed = False

    for i in range(7, 8):
        for j in range(120, 128):
            for k in range(0, 150):
                res = httpx.get(f"https://eberronmap.johnarcadian.com/worldbin/eberron/{i}/{j}/{k}.jpg")
       
                if(res.status_code == 200):
                    print("Good request")
                    write_path = Path(__file__).parent / "tiles" / f"{i}/{j}" 
                    write_path.mkdir(parents=True, exist_ok=True)

                    file_path = write_path / f"{k}.jpg"
                    file_path.write_bytes(res.content)
                else:
                    print(f"Bad request at {i}-{j}-{k}")
                    missed = True
                    break
            
        missed = False


if __name__ == "__main__":
    main()
