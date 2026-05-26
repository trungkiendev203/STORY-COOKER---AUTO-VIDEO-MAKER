import sys
try:
    from vieneu import Vieneu
    tts = Vieneu(mode='remote', api_base='http://bore.pub:19802/v1', model_name='pnnbao-ump/VieNeu-TTS')
    voices = tts.list_preset_voices()
    print("Voices:", voices)
    if voices:
        v_data = tts.get_preset_voice(voices[0][1])
        audio = tts.infer(text="Xin chào", voice=v_data)
        print("Audio type:", type(audio))
        if isinstance(audio, tuple):
            print("Audio length:", len(audio))
            for i, x in enumerate(audio):
                print(f"Item {i} type:", type(x))
except Exception as e:
    print("Error:", e)
