import google.generativeai as genai

genai.configure(api_key="AIzaSyBA0d_ulbXGtPTHI8X9rpRxwugBbmv9-7g")

for m in genai.list_models():
    print(m.name)
