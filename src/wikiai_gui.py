import sys
import os
import threading
import glob
import re
import time
from pathlib import Path

# GUI Imports
import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox

# Core Logic
from backend import WikiBackend

# Singleton Backend
backend = WikiBackend.get_instance()

# --- UI Components ---

class MessageBubble(ctk.CTkFrame):
    def __init__(self, master, text, sender="AI", sources=None, **kwargs):
        super().__init__(master, **kwargs)
        self.sender = sender
        self.master_scrollable = master
        
        # Colors & Alignment
        if sender == "User":
            self.fg_hex = "#1F6AA5" # Blue
            self.configure(fg_color=("#3B8ED0", self.fg_hex))
            self.text_color_hex = "white"
            self.pack(pady=2, padx=10, anchor="e")
        else:
            self.fg_hex = "#2B2B2B" # Dark Gray
            self.configure(fg_color=("#EBEBEB", self.fg_hex))
            self.text_color_hex = "white" # For dark mode
            self.pack(pady=2, padx=10, anchor="w", fill="x")

        self.grid_columnconfigure(0, weight=1)

        # 1. Status Log
        self.log_label = ctk.CTkLabel(
            self, text="", text_color="gray", font=("Consolas", 12), justify="left", anchor="w"
        )
        if sender == "AI":
            self.log_label.grid(row=0, column=0, padx=15, pady=(5, 0), sticky="w")

        # 2. Main Text (Rich Text)
        self.text_box = tk.Text(
            self, 
            bg=self.fg_hex,
            fg=self.text_color_hex,
            wrap="word",
            font=("Roboto", 14),
            bd=0,
            highlightthickness=0,
            relief="flat",
            height=1 
        )
        self.text_box.grid(row=1, column=0, padx=15, pady=10, sticky="ew")
        
        # Markdown Config
        self.text_box.tag_config("bold", font=("Roboto", 14, "bold"))
        self.text_box.tag_config("header", font=("Roboto", 16, "bold"))
        self.text_box.tag_config("italic", font=("Roboto", 14, "italic"))

        # Scroll Magic: Pass events to parent
        self.text_box.bind("<MouseWheel>", self.on_mouse_wheel)
        self.text_box.bind("<Button-4>", self.on_mouse_wheel)
        self.text_box.bind("<Button-5>", self.on_mouse_wheel)

        self.set_text(text)

        # 3. Sources Footer
        self.source_label = ctk.CTkLabel(
            self, text="", text_color=("gray40", "gray70"), font=("Roboto", 10), justify="left", anchor="w"
        )
        if sources:
            self.set_sources(sources)

        # 4. Hidden Reasoning Box
        self.reasoning_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.reasoning_box = ctk.CTkTextbox(self.reasoning_frame, height=100, font=("Consolas", 11))
        self.reasoning_box.pack(fill="x")
        self.toggle_btn = ctk.CTkButton(
            self.reasoning_frame, text="Hide Reasoning", height=20, width=100, 
            fg_color="transparent", border_width=1, text_color=("gray10", "gray90"),
            command=self.toggle_thought
        )
        self.toggle_btn.pack(anchor="w", pady=(5,0))

    def on_mouse_wheel(self, event):
        try:
            if event.num == 4:
                self.master.master.yview_scroll(-1, "units")
            elif event.num == 5:
                self.master.master.yview_scroll(1, "units")
            else:
                self.master.master.yview_scroll(int(-1*(event.delta/120)), "units")
            return "break"
        except:
            pass

    def add_log(self, text):
        current = self.log_label.cget("text")
        lines = current.split('\n')
        if len(lines) > 3: lines = lines[-3:]
        new_log = "\n".join(lines) + ("\n" if current else "") + text
        self.log_label.configure(text=new_log)
        self.update_idletasks()

    def set_text(self, raw_text):
        self.text_box.configure(state="normal")
        self.text_box.delete("0.0", "end")
        self.apply_markdown(raw_text)
        
        # Delay height update to allow layout to settle
        # If we calculate immediately, width might be 1, causing massive wrapping count
        self.after(50, self.update_height)
        
        self.text_box.configure(state="disabled")

    def update_text(self, new_text):
        self.set_text(new_text)

    def update_height(self):
        try:
            if not self.text_box.winfo_exists(): return
            
            # If width is too small (unmapped), reschedule
            if self.text_box.winfo_width() < 50:
                self.after(100, self.update_height)
                return

            # Calculate wrapped lines
            num_lines = self.text_box.count("1.0", "end", "displaylines")
            if num_lines:
                # Add a tiny buffer (+1) sometimes helps with padding cutoffs
                count = int(num_lines[0])
                self.text_box.configure(height=count)
        except:
            pass

    def apply_markdown(self, text):
        lines = text.split('\n')
        for line in lines:
            tags = []
            if line.startswith("### "):
                line = line[4:]
                tags.append("header")
            elif line.startswith("## "):
                line = line[3:]
                tags.append("header")
            elif line.startswith("# "):
                line = line[2:]
                tags.append("header")
            
            parts = re.split(r'(\$\$\.*\$\$|\*.*\*)', line)
            for part in parts:
                local_tags = list(tags)
                if part.startswith("**") and part.endswith("**"):
                    part = part[2:-2]
                    local_tags.append("bold")
                elif part.startswith("*") and part.endswith("*"):
                    part = part[1:-1]
                    local_tags.append("italic")
                
                self.text_box.insert("end", part, tuple(local_tags))
            
            self.text_box.insert("end", "\n")

    def set_sources(self, sources):
        if not sources: return
        txt = "Sources: " + ", ".join(sources)
        self.source_label.configure(text=txt)
        self.source_label.grid(row=3, column=0, padx=15, pady=(0, 5), sticky="w")

    def show_reasoning(self, text):
        self.reasoning_box.insert("0.0", text)
        self.reasoning_box.configure(state="disabled")
        self.toggle_btn.configure(command=self.toggle_thought, text="Show Reasoning")
        self.reasoning_box.pack_forget() 
        self.reasoning_frame.grid(row=2, column=0, padx=15, pady=5, sticky="ew")

    def toggle_thought(self):
        if self.reasoning_box.winfo_ismapped():
            self.reasoning_box.pack_forget()
            self.toggle_btn.configure(text="Show Reasoning")
        else:
            self.reasoning_box.pack(fill="x", pady=(0,5))
            self.toggle_btn.configure(text="Hide Reasoning")

    def stream_reasoning(self, token):
        try:
            if not self.winfo_exists(): return
            if not self.reasoning_box.winfo_ismapped():
                self.reasoning_box.pack(fill="x", pady=(0,5))
                self.reasoning_box.configure(height=150) 
            self.reasoning_box.configure(state="normal")
            self.reasoning_box.insert("end", token)
            self.reasoning_box.configure(state="disabled")
            self.reasoning_box.see("end")
        except Exception: pass

class WikiAIApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("WikiPreparedAI (Beta)")
        self.geometry("1100x800")
        ctk.set_appearance_mode("Dark")
        
        self.zim_path = None
        self.model_path = None
        
        self.history = [] 
        self.last_wiki_context = ""
        
        self.setup_layout()
        self.check_files()

    def setup_layout(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.sidebar = ctk.CTkFrame(self, width=240, corner_radius=0)
        self.sidebar.grid(row=0, column=0, rowspan=2, sticky="nsew")
        self.sidebar.grid_rowconfigure(6, weight=1)

        ctk.CTkLabel(self.sidebar, text="WikiPreparedAI", font=("Roboto", 22, "bold")).grid(row=0, column=0, padx=20, pady=(30, 5))
        ctk.CTkLabel(self.sidebar, text="OFFLINE BETA", font=("Roboto", 10), text_color="orange").grid(row=1, column=0, padx=20, pady=(0, 20))

        ctk.CTkLabel(self.sidebar, text="Mode:", font=("Roboto", 12)).grid(row=2, column=0, padx=20, sticky="w")
        self.mode_switch = ctk.CTkSegmentedButton(self.sidebar, values=["Wiki Search", "Chat Only"], command=self.update_mode_info)
        self.mode_switch.set("Wiki Search")
        self.mode_switch.grid(row=3, column=0, padx=20, pady=(0, 10), sticky="ew")
        
        self.mode_info_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        self.mode_info_frame.grid(row=4, column=0, padx=20, pady=5, sticky="ew")
        
        self.mode_info_label = ctk.CTkLabel(
            self.mode_info_frame, 
            text="HIGH ACCURACY | SLOW\nReads local encyclopedia.\nBest for facts & survival.", 
            font=("Roboto", 11), text_color="#4CAF50", justify="left", anchor="w"
        )
        self.mode_info_label.pack(fill="x")

        self.clear_btn = ctk.CTkButton(self.sidebar, text="Clear Chat", fg_color=("#3A3A3A", "#3A3A3A"), corner_radius=0, border_width=1, 
                                       text_color=("gray90", "gray90"), hover_color=("gray40", "gray40"), command=self.clear_chat)
        self.clear_btn.grid(row=5, column=0, padx=20, pady=20, sticky="ew")

        self.model_status = ctk.CTkLabel(self.sidebar, text="Model: --", text_color="gray")
        self.model_status.grid(row=7, column=0, padx=20, pady=2, sticky="w")
        self.zim_status = ctk.CTkLabel(self.sidebar, text="Wiki: --", text_color="gray")
        self.zim_status.grid(row=8, column=0, padx=20, pady=2, sticky="w")

        ctk.CTkButton(self.sidebar, text="Settings", corner_radius=0, command=self.open_settings).grid(row=9, column=0, padx=20, pady=20)

        self.chat_area = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.chat_area.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)

        self.bottom_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.bottom_frame.grid(row=1, column=1, sticky="ew", padx=20, pady=(0, 20))
        
        self.input_entry = ctk.CTkEntry(self.bottom_frame, placeholder_text="Ask a question...", height=50, font=("Roboto", 16))
        self.input_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.input_entry.bind("<Return>", self.start_turn)

        self.send_btn = ctk.CTkButton(self.bottom_frame, text="Send", width=100, height=50, corner_radius=0, font=("Roboto", 14, "bold"), command=self.start_turn)
        self.send_btn.pack(side="right")

    def update_mode_info(self, value):
        if value == "Wiki Search":
            self.mode_info_label.configure(
                text="HIGH ACCURACY | SLOW\nReads local encyclopedia.\nBest for facts & survival.",
                text_color="#4CAF50" 
            )
        else:
            self.mode_info_label.configure(
                text="INSTANT SPEED | LOW ACCURACY\nChatbot only. No search.\nMay invent facts.",
                text_color="#FF9800" 
            )

    def clear_chat(self):
        self.history = []
        self.last_wiki_context = ""
        for widget in self.chat_area.winfo_children():
            widget.destroy()
        self.mode_switch.set("Wiki Search")

    def start_turn(self, event=None):
        q = self.input_entry.get().strip()
        if not q: return
        self.input_entry.delete(0, "end")
        
        self.add_user_message(q)
        self.current_ai_msg = self.add_ai_message("...")
        
        mode = self.mode_switch.get()
        threading.Thread(target=self.run_pipeline, args=(q, mode)).start()

    def run_pipeline(self, question, mode):
        self.history.append({"role": "user", "content": question})
        
        if mode == "Chat Only":
            self.current_ai_msg.add_log("Chatting from memory...")
            prompt_messages = []
            if self.last_wiki_context:
                prompt_messages.append({"role": "system", "content": f"Use this context if relevant:\n{self.last_wiki_context[:4000]}"})
            prompt_messages.extend(self.history[-5:])
            self.stream_response(prompt_messages)
            return

        self.current_ai_msg.add_log("Brainstorming search terms...")
        history_text = "\n".join([f"{m['role']}: {m['content']}" for m in self.history[-3:]])
        prompt = f"""Task: You are a helpful Wikipedia search assistant. 
        Conversation:\n{history_text}
        Current Question: "{question}"
        
        Generate 5 distinct Wikipedia search queries to answer this question.
        Rule 1: The FIRST query must be the simple, one-word or two-word Main Topic (e.g., "Christmas", "Generator", "Fire").
        Rule 2: The other queries can be specific phrases.
        Rule 3: Output ONLY the queries, one per line. No numbering, no bullets.
        
        Queries:"""
        
        msg = [{"role": "user", "content": prompt}]
        raw_queries = backend.run_llm(msg, max_tokens=600)
        
        print(f"\n[DEBUG] Raw Queries Output:\n{raw_queries}\n")
        
        clean_q = re.sub(r'<think>.*?</think>', '', raw_queries, flags=re.DOTALL).strip()
        if "<think>" in clean_q: clean_q = clean_q.split("</think>")[-1].strip()
        
        queries = []
        for line in clean_q.split('\n'):
            line = line.strip()
            line = re.sub(r'^\d+[\.\)]\s*', '', line)
            line = re.sub(r'^[\-\*]\s*', '', line)
            line = line.replace('"', '').replace("'", "")
            if line:
                queries.append(line)
        
        queries = queries[:5]
        print(f"[DEBUG] Parsed Queries: {queries}")
        
        self.current_ai_msg.add_log(f"Searching for: {', '.join(queries[:3])}...")
        
        raw_candidates = []
        for q in queries:
            raw_candidates.extend(backend.search_exact(q))
        
        # Dedupe
        raw_candidates = list(set(raw_candidates))
        
        if not raw_candidates:
            print("[DEBUG] No results for generated queries. Trying raw question.")
            raw_candidates = backend.search_exact(question)
            
        if not raw_candidates:
            self.current_ai_msg.update_text("I found no relevant articles. Switching to general knowledge...")
            self.current_ai_msg.add_log("Search failed. Answering from memory.")
            self.stream_response(self.history[-5:])
            return

        self.current_ai_msg.add_log(f"Analyzing {len(raw_candidates)} candidates...")
        final_articles = self.rerank_candidates(question, raw_candidates)

        self.current_ai_msg.add_log(f"Reading {len(final_articles)} articles...")
        new_context = ""
        used_sources = []
        for path in final_articles:
            title = path.replace("A/", "").replace("_", " ")
            self.current_ai_msg.add_log(f"Reading: {title}")
            text = backend.get_article_content(path)
            new_context += f"\n--- Article: {path} ---\n{text}"
            used_sources.append(title)
            
        self.last_wiki_context = new_context
        
        self.current_ai_msg.add_log("Synthesizing answer...")
        
        final_messages = [
            {"role": "system", "content": f"Use the following context to answer the user.\nContext:\n{self.last_wiki_context[:12000]}"},
        ]
        final_messages.append({"role": "user", "content": question})
        
        self.stream_response(final_messages, sources=used_sources)

    def rerank_candidates(self, question, candidates):
        if len(candidates) <= 2: return candidates
        candidates_str = "\n".join(candidates)
        prompt = f"""Task: Select the top 2 most relevant Wikipedia article paths from the list below to answer the user's question.
        User Question: "{question}"
        Candidates:
        {candidates_str}
        Output ONLY the exact paths of the 2 best articles, one per line.
        """
        raw_picks = backend.run_llm([{"role": "user", "content": prompt}], max_tokens=200)
        clean_picks = re.sub(r'<think>.*?</think>', '', raw_picks, flags=re.DOTALL).strip()
        best_picks = []
        for line in clean_picks.split('\n'):
            line = line.strip().replace('"', '').replace("'", "")
            for cand in candidates:
                if line in cand or cand in line:
                    if cand not in best_picks:
                        best_picks.append(cand)
        if not best_picks: return candidates[:2]
        return best_picks[:2]

    def stream_response(self, messages, sources=None):
        self.is_thinking = False
        self.answer_text = ""
        self.thought_buffer = ""
        self.has_started_answer = False
        
        backend.run_llm(messages, max_tokens=2048, stream=True, callback=lambda t: self.on_gui_stream(self.current_ai_msg, t))
        
        self.after(0, lambda: self.finalize_turn(sources))

    def on_gui_stream(self, bubble, text):
        try:
            if not bubble.winfo_exists(): return
        except: return

        if "<think>" in text:
            self.is_thinking = True
            text = text.replace("<think>", "")
        
        if "</think>" in text:
            parts = text.split("</think>")
            if parts[0]: 
                self.thought_buffer += parts[0]
                bubble.stream_reasoning(parts[0])
            self.is_thinking = False
            self.has_started_answer = True
            if len(parts) > 1: 
                self.answer_text += parts[1]
                bubble.update_text(self.answer_text)
            return

        if self.is_thinking:
            self.thought_buffer += text
            bubble.stream_reasoning(text)
        else:
            self.answer_text += text
            bubble.update_text(self.answer_text)
        
        # Smart Autoscroll
        if len(self.answer_text) % 5 == 0:
             self.scroll_to_bottom()

    def scroll_to_bottom(self):
        try:
            y_pos = self.chat_area._parent_canvas.yview()
            if y_pos[1] >= 0.99:
                self.chat_area._parent_canvas.yview_moveto(1.0)
        except: pass

    def finalize_turn(self, sources):
        self.history.append({"role": "assistant", "content": self.answer_text})
        if sources: self.current_ai_msg.set_sources(sources)
        if self.thought_buffer: self.current_ai_msg.show_reasoning(self.thought_buffer)
        self.current_ai_msg.add_log("Done.")

    def add_user_message(self, text):
        msg = MessageBubble(self.chat_area, text=text, sender="User")
        self.chat_area.update_idletasks()
        self.chat_area._parent_canvas.yview_moveto(1.0)

    def add_ai_message(self, text="", **kwargs):
        msg = MessageBubble(self.chat_area, text=text, sender="AI", **kwargs)
        self.chat_area.update_idletasks()
        self.chat_area._parent_canvas.yview_moveto(1.0)
        return msg

    def check_files(self):
        zim, model = backend.initialize_paths(self.zim_path, self.model_path)
        self.zim_path = zim
        self.model_path = model

        if self.model_path:
            self.model_status.configure(text="Model: Ready", text_color="green")
            threading.Thread(target=self.load_model).start()
        if self.zim_path:
            self.zim_status.configure(text=f"Wiki: {os.path.basename(self.zim_path)[:15]}...", text_color="green")

    def load_model(self):
        self.model_status.configure(text="Model: Loading...", text_color="orange")
        success = backend.load_resources(load_zim=True)
        # Using simple check if loaded
        if success.get('model') == "Loaded":
             self.model_status.configure(text="Model: Loaded", text_color="green")
        else:
             self.model_status.configure(text="Model: Error", text_color="red")

    def open_settings(self):
        if hasattr(self, 'settings_window') and self.settings_window is not None and self.settings_window.winfo_exists():
            self.settings_window.lift()
            return

        self.settings_window = ctk.CTkToplevel(self)
        self.settings_window.title("Settings")
        self.settings_window.geometry("500x250")
        self.settings_window.resizable(False, False)
        
        ctk.CTkLabel(self.settings_window, text="AI Model Path (.gguf):", font=("Roboto", 12, "bold")).pack(pady=(20, 5), padx=20, anchor="w")
        self.model_entry = ctk.CTkEntry(self.settings_window, width=350)
        self.model_entry.pack(pady=0, padx=20, side="top", anchor="w")
        if self.model_path: self.model_entry.insert(0, self.model_path)
        ctk.CTkButton(self.settings_window, text="Browse", width=80, command=self.browse_model).place(x=380, y=50)

        ctk.CTkLabel(self.settings_window, text="Wiki File Path (.zim):", font=("Roboto", 12, "bold")).pack(pady=(20, 5), padx=20, anchor="w")
        self.zim_entry = ctk.CTkEntry(self.settings_window, width=350)
        self.zim_entry.pack(pady=0, padx=20, side="top", anchor="w")
        if self.zim_path: self.zim_entry.insert(0, self.zim_path)
        ctk.CTkButton(self.settings_window, text="Browse", width=80, command=self.browse_zim).place(x=380, y=130)

        ctk.CTkButton(self.settings_window, text="Save & Reload", fg_color="#2CC985", text_color="white", width=200, command=self.save_settings).pack(pady=30, side="bottom")

    def browse_model(self):
        filename = ctk.filedialog.askopenfilename(filetypes=[("GGUF Models", "*.gguf")])
        if filename:
            self.model_entry.delete(0, "end")
            self.model_entry.insert(0, filename)

    def browse_zim(self):
        filename = ctk.filedialog.askopenfilename(filetypes=[("ZIM Archives", "*.zim")])
        if filename:
            self.zim_entry.delete(0, "end")
            self.zim_entry.insert(0, filename)

    def save_settings(self):
        new_model = self.model_entry.get().strip()
        new_zim = self.zim_entry.get().strip()
        reload_model = (new_model != self.model_path)
        self.model_path = new_model if new_model else None
        self.zim_path = new_zim if new_zim else None
        self.settings_window.destroy()
        self.check_files()
        if reload_model and self.model_path:
            threading.Thread(target=self.load_model).start()

if __name__ == "__main__":
    app = WikiAIApp()
    app.mainloop()
