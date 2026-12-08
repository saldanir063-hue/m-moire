"""Option 1 demo: free stock footage (Mixkit) + voice + word captions.
python3 -I stock_demo.py <voice_dir> <clips_dir> out.mp4"""
import json, subprocess, sys, os
V, C, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
TIM = json.load(open(f"{V}/timings.json"))
# (clip id, start offset in clip, grade) per story line
SHOTS = [("31414", 1.0, "blue"), ("46741", 0.5, "cold"), ("45584", 6.0, "cold"), ("3113", 1.0, "dim"),
         ("31414", 7.0, "blue"), ("31413", 2.0, "blue"), ("46741", 4.0, "red")]
GRADE = {"blue": "eq=contrast=1.15:saturation=0.55:brightness=-0.06",
         "cold": "eq=contrast=1.2:saturation=0.4:brightness=-0.04",
         "dim": "eq=contrast=1.2:saturation=0.5:brightness='-0.04-0.18*min(1,t/2.0)':eval=frame",
         "red": "eq=contrast=1.25:saturation=0.7:brightness=-0.05,colorchannelmixer=rr=1.25:gg=0.75:bb=0.75"}
work = os.path.dirname(OUT); segs = []
for i, (clip, off, g) in enumerate(SHOTS):
    dur = (TIM[i + 1]["start"] if i + 1 < len(TIM) else TIM[i]["end"] + 1.2) - TIM[i]["start"]
    seg = f"{work}/seg{i}.mp4"
    # 9:16 crop with slow push-in + drift, grade, grain, vignette
    vf = (f"crop=405:720:'(iw-405)/2+30*sin(t/2.5)':0,scale=1080:1920:flags=lanczos,"
          f"scale='1080*(1+0.05*t/{dur:.2f})':-1:eval=frame,crop=1080:1920,{GRADE[g]},noise=alls=14:allf=t,vignette=PI/4,fps=30,setsar=1")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(off), "-i", f"{C}/{clip}.mp4", "-t", f"{dur:.3f}", "-an",
                    "-vf", vf, "-c:v", "libx264", "-crf", "19", "-preset", "veryfast", "-pix_fmt", "yuv420p", seg], check=True)
    segs.append(seg)
open(f"{work}/segs.txt", "w").write("".join(f"file '{s}'\n" for s in segs))
total = TIM[-1]["end"] + 1.2
# white flash on cuts to the eye shots, captions, dark drone under the voice
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{work}/segs.txt", "-i", f"{V}/vo.wav",
    "-f", "lavfi", "-i", f"anoisesrc=color=brown:amplitude=0.5:d={total:.2f}", "-f", "lavfi", "-i", f"sine=f=55:d={total:.2f}",
    "-filter_complex",
    f"[0:v]ass={V}/captions.ass[v];"
    f"[2:a]lowpass=f=300,volume=0.10[n];[3:a]volume=0.05[s];[1:a]loudnorm=I=-15[vo];[vo][n][s]amix=inputs=3:normalize=0,alimiter=limit=0.95[a]",
    "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "19", "-preset", "veryfast", "-c:a", "aac", "-b:a", "192k", "-t", f"{total:.2f}", OUT], check=True)
print("done", OUT)
