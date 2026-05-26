import os
import subprocess
import time

def main():
    print("Tao thu muc test...")
    os.makedirs("test_amix", exist_ok=True)
    temp_dir = "test_amix"
    
    # Tao 1 silence base
    silence_path = os.path.join(temp_dir, "base.wav")
    subprocess.run([
        "ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=channel_layout=mono:sample_rate=24000",
        "-t", "50", "-acodec", "pcm_s16le", silence_path
    ])
    
    adjusted_paths = []
    # Tao 700 file am thanh
    print("Tao 700 file wav...")
    for i in range(700):
        out = os.path.join(temp_dir, f"file_{i}.wav")
        # dung sine wave ngan 0.1s cho le
        if not os.path.exists(out):
            subprocess.run([
                "ffmpeg", "-y", "-f", "lavfi", "-i", "sine=frequency=1000:duration=0.1",
                "-acodec", "pcm_s16le", "-ar", "24000", out
            ], stderr=subprocess.DEVNULL)
        adjusted_paths.append(out)
    
    recalculated = []
    for i in range(700):
        recalculated.append({"new_start": i * 0.05, "tts_dur": 0.1, "text": ""})
        
    BATCH_SIZE = 50
    current_base = silence_path
    
    print("Bat dau tron audio...")
    for batch_i in range(0, len(recalculated), BATCH_SIZE):
        batch = recalculated[batch_i:batch_i+BATCH_SIZE]
        batch_paths = adjusted_paths[batch_i:batch_i+BATCH_SIZE]
        
        inputs = ["-i", current_base]
        filter_parts = []
        mix_inputs = "[0]"
        
        for k, (rec, adj_path) in enumerate(zip(batch, batch_paths)):
            inputs.extend(["-i", adj_path])
            
            delay_ms = int(rec["new_start"] * 1000)
            idx = k + 1  # Base is 0, so first adj_path is 1
            filter_parts.append(f"[{idx}]adelay={delay_ms}|{delay_ms}[d{k}]")
            mix_inputs += f"[d{k}]"
        
        filter_str = ";".join(filter_parts)
        filter_str += f";{mix_inputs}amix=inputs={len(batch)+1}:duration=first:dropout_transition=0:normalize=0[out]"
        
        out_batch = os.path.join(temp_dir, f"_mixed_batch_{batch_i}.wav")
        
        cmd = ["ffmpeg", "-y"] + inputs + [
            "-filter_complex", filter_str,
            "-map", "[out]",
            "-acodec", "pcm_s16le",
            "-ar", "24000",
            out_batch
        ]
        
        print(f"Running batch {batch_i}...")
        res = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
        if res.returncode != 0:
            print(f"FAILED AT BATCH {batch_i}!")
            print(res.stderr[-1000:])
            return
            
        current_base = out_batch
        
    print("Thanh cong!")

if __name__ == '__main__':
    main()
