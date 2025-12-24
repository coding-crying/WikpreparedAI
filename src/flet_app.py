import flet as ft
from backend import WikiBackend
import threading
import time

backend = WikiBackend.get_instance()

def main(page: ft.Page):
    page.title = "WikiPreparedAI (Portable)"
    page.theme_mode = ft.ThemeMode.DARK
    page.padding = 10
    page.window_width = 1000
    page.window_height = 800

    # --- State ---
    zim_path, model_path = backend.initialize_paths()
    init_status = backend.load_resources()

    # --- UI Elements ---
    
    # Header
    header = ft.Row(
        [
            ft.Text("WikiPreparedAI", size=20, weight="bold", color=ft.colors.BLUE_200),
            ft.Container(
                content=ft.Text(f"Wiki: {zim_path if zim_path else 'None'} | Model: {model_path if model_path else 'None'}", size=12, color=ft.colors.GREY_400),
                padding=ft.padding.only(left=20)
            )
        ],
        alignment=ft.MainAxisAlignment.START
    )

    # Chat Area
    chat_list = ft.ListView(
        expand=True,
        spacing=10,
        padding=20,
        auto_scroll=True,
    )

    def add_message(text, sender="AI"):
        is_user = (sender == "User")
        
        # Markdown for AI, Text for User
        content = ft.Markdown(
            text, 
            selectable=True, 
            code_theme="atom-one-dark",
            on_tap_link=lambda e: page.launch_url(e.data)
        ) if not is_user else ft.Text(text, size=16)

        msg_bubble = ft.Container(
            content=content,
            bgcolor=ft.colors.BLUE_GREY_900 if is_user else ft.colors.GREY_900,
            padding=15,
            border_radius=10,
            margin=ft.margin.only(left=50 if is_user else 0, right=0 if is_user else 50),
            alignment=ft.alignment.center_right if is_user else ft.alignment.center_left,
        )
        
        chat_list.controls.append(msg_bubble)
        page.update()
        return content # Return control to update later if streaming

    # Input Area
    prompt_field = ft.TextField(
        expand=True,
        border_color=ft.colors.TRANSPARENT,
        filled=True,
        hint_text="Ask a question...",
        on_submit=lambda e: send_message(None)
    )

    def send_message(e):
        text = prompt_field.value
        if not text: return
        
        prompt_field.value = ""
        prompt_field.focus()
        page.update()

        add_message(text, "User")
        
        # Placeholder for AI response
        ai_markdown = add_message("...", "AI")
        
        # Thread processing
        threading.Thread(target=process_pipeline, args=(text, ai_markdown)).start()

    def process_pipeline(text, markdown_control):
        # 1. Wiki Search Steps
        status_text = [] # To aggregate thought process
        
        def update_ui(new_content):
            markdown_control.value = new_content
            page.update()

        # Step A: Keywords
        prompt = f"Generate 3 keywords for: {text}\nKeywords:"
        kws = backend.run_llm([{"role": "user", "content": prompt}], max_tokens=50)
        keywords = [k.strip() for k in kws.split('\n') if k.strip()][:3]
        if not keywords: keywords = [text]
        
        # Step B: Search
        update_ui(f"*Searching for: {', '.join(keywords)}...*")
        candidates = []
        for k in keywords:
            candidates.extend(backend.search_exact(k, limit=2))
        candidates = list(set(candidates))
        
        # Step C: Read
        context = ""
        if candidates:
            update_ui(f"*Reading {len(candidates)} articles...*")
            for c in candidates:
                content = backend.get_article_content(c, max_length=2000)
                context += f"\nArticle: {c}\n{content}\n"
        else:
            update_ui("*No local articles found. Checking memory...*")

        # Step D: Stream Answer
        messages = [
            {"role": "system", "content": f"Context:\n{context}" if context else "You are helpful."},
            {"role": "user", "content": text}
        ]
        
        full_response = ""
        def on_token(token):
            nonlocal full_response
            full_response += token
            # Update UI every few tokens to avoid flicker overload
            if len(full_response) % 3 == 0:
                markdown_control.value = full_response
                page.update()

        backend.run_llm(messages, stream=True, callback=on_token)
        
        # Final flush
        markdown_control.value = full_response
        page.update()

    send_btn = ft.IconButton(icon=ft.icons.SEND_ROUNDED, on_click=send_message)

    input_container = ft.Container(
        content=ft.Row([prompt_field, send_btn]),
        padding=10,
        bgcolor=ft.colors.SURFACE_VARIANT,
        border_radius=30
    )

    # Layout
    page.add(
        header,
        ft.Divider(color=ft.colors.TRANSPARENT),
        chat_list,
        input_container
    )
    
    # Welcome
    add_message("Welcome! System checked. Ready to search offline.", "AI")
    page.update()

if __name__ == "__main__":
    ft.app(target=main)
