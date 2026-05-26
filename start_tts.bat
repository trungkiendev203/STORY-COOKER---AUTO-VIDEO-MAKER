@echo off
echo Dang khoi dong TTS Server...
echo Lenh thuc thi: docker run --gpus all -p 23333:23333 -v tts_cache:/root/.cache/huggingface pnnbao/vieneu-tts:serve --model pnnbao-ump/VieNeu-TTS --tunnel

:: Kiem tra neu container cu van dang chay thi dung no
docker stop vieneu-tts-server 2>nul
docker rm vieneu-tts-server 2>nul

:: Chay container moi voi cache volume
docker run --name vieneu-tts-server --gpus all -p 23333:23333 -v tts_cache:/root/.cache/huggingface pnnbao/vieneu-tts:serve --model pnnbao-ump/VieNeu-TTS --tunnel

pause
