import gradio as gr
import os
from moviepy import VideoFileClip
import pysrt
from groq import Groq

# ၁။ API Key ကို Save လုပ်ပြီး မှန်/မမှန် စစ်ဆေးမည့် လုပ်ဆောင်ချက်
def save_api_key(key_input):
    if not key_input or not key_input.strip():
        return "", "❌ ကျေးဇူးပြု၍ Groq API Key ကို ထည့်သွင်းပေးပါ။"
    
    try:
        client = Groq(api_key=key_input.strip())
        client.models.list() 
        return key_input.strip(), "✅ Key မှန်ကန်ပါသည်။ အောင်မြင်စွာ Save လုပ်ပြီးပါပြီ!"
    except Exception as e:
        return "", f"❌ API Key မှားယွင်းနေပါသည်။ (Invalid API Key)\nအသေးစိတ်: {str(e)}"

# ၂။ စာတန်းထိုး ထုတ်ယူမည့် အဓိက လုပ်ဆောင်ချက်
def generate_subtitle(video_file, saved_api_key):
    if not saved_api_key:
        return None, "❌ ကျေးဇူးပြု၍ API Key ကို အရင် Save လုပ်ပေးပါ။", ""
    
    if video_file is None:
        return None, "❌ ကျေးဇူးပြု၍ ဗီဒီယိုဖိုင် တစ်ခု ရွေးချယ်ပေးပါ။", ""

    video_path = video_file
    audio_file = "temp_audio.wav"
    base_name = os.path.splitext(video_path)[0]
    srt_file = f"{base_name}_original.srt"
    
    try:
        client = Groq(api_key=saved_api_key)
        
        video = VideoFileClip(video_path)
        video.audio.write_audiofile(audio_file, logger=None)
        video.close()
        
        with open(audio_file, "rb") as file:
            transcription = client.audio.transcriptions.create(
                file=(audio_file, file.read()),
                model="whisper-large-v3",
                language="zh", 
                temperature=0.0,
                response_format="verbose_json"
            )
        
        segments = transcription.segments if hasattr(transcription, 'segments') else transcription.get('segments', [])
        subs = pysrt.SubRipFile()
        
        sub_index = 1
        for segment in segments:
            start_s = segment['start'] if isinstance(segment, dict) else segment.start
            end_s = segment['end'] if isinstance(segment, dict) else segment.end
            text = segment['text'] if isinstance(segment, dict) else segment.text
            text = text.strip()
            
            if not text:
                continue
                
            total_chars = len(text)
            total_duration = end_s - start_s
            chunk_size = 15 
            
            if total_chars > chunk_size and total_duration > 1.0:
                chunks = [text[i:i+chunk_size] for i in range(0, total_chars, chunk_size)]
                chunk_duration = total_duration / len(chunks)
                
                for i, chunk in enumerate(chunks):
                    c_start = start_s + (i * chunk_duration)
                    c_end = c_start + chunk_duration
                    
                    item = pysrt.SubRipItem(
                        index=sub_index,
                        start=pysrt.SubRipTime(milliseconds=int(c_start * 1000)),
                        end=pysrt.SubRipTime(milliseconds=int(c_end * 1000)),
                        text=chunk.strip()
                    )
                    subs.append(item)
                    sub_index += 1
            else:
                item = pysrt.SubRipItem(
                    index=sub_index,
                    start=pysrt.SubRipTime(milliseconds=int(start_s * 1000)),
                    end=pysrt.SubRipTime(milliseconds=int(end_s * 1000)),
                    text=text
                )
                subs.append(item)
                sub_index += 1
        
        subs.save(srt_file, encoding='utf-8')
        
        if os.path.exists(audio_file):
            os.remove(audio_file)
            
        with open(srt_file, "r", encoding="utf-8") as f:
            srt_content = f.read()
            
        return srt_file, "✅ စာတန်းထိုး ထုတ်ယူခြင်း အောင်မြင်စွာ ပြီးမြောက်ပါပြီ!", srt_content
        
    except Exception as e:
        return None, f"❌ လုပ်ငန်းစဉ် အမှားအယွင်း ဖြစ်ပေါ်နေပါသည်: {str(e)}", ""

# ၃။ Button အဖွင့်/အပိတ် ထိန်းချုပ်မည့် လုပ်ဆောင်ချက် 
def toggle_button(video):
    if video is not None:
        return gr.update(interactive=True)
    else:
        return gr.update(interactive=False)

# ၄။ Login စစ်ဆေးမည့် လုပ်ဆောင်ချက်
def authenticate(username, password):
    if username == "user" and password == "123123":
        # Login အောင်မြင်ပါက Login Tab ပိတ်ပြီး Main App Tab ကို ပြမယ်
        return gr.update(visible=False), gr.update(visible=True), "✅ အောင်မြင်စွာ ဝင်ရောက်ပြီးပါပြီ!"
    else:
        return gr.update(visible=True), gr.update(visible=False), "❌ Username သို့မဟုတ် Password မှားယွင်းနေပါသည်။"

# ----------------- Gradio Web Interface တည်ဆောက်ခြင်း -----------------
with gr.Blocks(title="AI Auto Subtitle Generator") as demo:
    
    saved_key_state = gr.State("")
    
    # ------------------ LOGIN COLUMN / SECTION ------------------
    with gr.Column(visible=True) as login_column:
        gr.Markdown("# 🔐 System Login")
        gr.Markdown("ကျေးဇူးပြု၍ ဆော့ဖ်ဝဲလ်အသုံးပြုရန် **Username** နှင့် **Password** ထည့်သွင်းပါ။")
        
        with gr.Row():
            with gr.Column(scale=1):
                username_input = gr.Textbox(label="Username", placeholder="user လို့ထည့်ပါ")
                password_input = gr.Textbox(label="Password", type="password", placeholder="123123 လို့ထည့်ပါ")
                login_btn = gr.Button("🔑 ဝင်မည် (Login)", variant="primary")
                login_status = gr.Markdown("")

    # ------------------ MAIN APP COLUMN / SECTION ------------------
    with gr.Column(visible=False) as main_app_column:
        gr.Markdown("# 🎥 AI Auto Subtitle Generator (Cloud Ready)")
        gr.Markdown("အောက်ပါ Box တွင် မိမိ၏ **Groq API Key** နှင့် ဗီဒီယိုဖိုင်ကို ထည့်သွင်း၍ အသုံးပြုနိုင်ပါသည်။")
        
        with gr.Row():
            with gr.Column():
                gr.Markdown("### အဆင့် (၁) - API Key ထည့်သွင်းရန်")
                api_key_input = gr.Textbox(label="🔑 မိမိ၏ Groq API Key ထည့်ပါ", type="password", placeholder="gsk_xxxxxxxxxxxxxxxxxxxxxxxxxxx")
                save_key_btn = gr.Button("💾 Key ကို Save လုပ်မည်")
                key_status_output = gr.Textbox(label="Key အခြေအနေ (Key Status)", interactive=False)
                
                gr.Markdown("<br>### အဆင့် (၂) - ဗီဒီယို ရွေးချယ်ရန်")
                video_input = gr.Video(label="ဗီဒီယိုဖိုင် ထည့်ပါ (Upload Video)")
                submit_btn = gr.Button("🚀 စာတန်းထိုး စတင်ထုတ်ယူမည်", variant="primary", interactive=False)
            
            with gr.Column():
                status_output = gr.Textbox(label="အခြေအနေ (Status)")
                file_output = gr.File(label="ထွက်လာသော SRT ဖိုင် ဒေါင်းလုဒ်ယူရန်")
                srt_text_output = gr.Textbox(label="SRT စာသားများ", lines=12)
                copy_btn = gr.Button("📋 စာသားအားလုံးကို Copy ကူးမည် (Copy All)")
                
    # Event Bindings
    login_btn.click(
        fn=authenticate,
        inputs=[username_input, password_input],
        outputs=[login_column, main_app_column, login_status]
    )
    
    # Enter ခလုတ်နှိပ်၍ Login ဝင်နိုင်ရန်
    password_input.submit(
        fn=authenticate,
        inputs=[username_input, password_input],
        outputs=[login_column, main_app_column, login_status]
    )
            
    save_key_btn.click(
        fn=save_api_key,
        inputs=[api_key_input],
        outputs=[saved_key_state, key_status_output]
    )
            
    video_input.change(fn=toggle_button, inputs=video_input, outputs=submit_btn)

    submit_btn.click(
        fn=generate_subtitle,
        inputs=[video_input, saved_key_state], 
        outputs=[file_output, status_output, srt_text_output]
    )
    
    copy_btn.click(
        fn=None,
        inputs=[srt_text_output],
        outputs=[],
        js="(text) => { navigator.clipboard.writeText(text); alert('စာသားအားလုံးကို အောင်မြင်စွာ Copy ကူးယူပြီးပါပြီ!'); }"
    )

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 7860))
    demo.launch(server_name="0.0.0.0", server_port=port)
