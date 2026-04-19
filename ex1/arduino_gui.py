"""
Arduino Relay GUI - 아두이노 그래픽 제어 프로그램
tkinter 기반으로 아두이노 핀을 시각적으로 제어합니다.

실행: python arduino_gui.py
"""

import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time
from arduino_relay import ArduinoRelay, ArduinoError


# ── 색상 테마 ──────────────────────────────────────────────
COLORS = {
    "bg": "#1e1e2e",
    "surface": "#2a2a3d",
    "surface2": "#353550",
    "primary": "#7c3aed",
    "primary_hover": "#6d28d9",
    "success": "#22c55e",
    "danger": "#ef4444",
    "warning": "#f59e0b",
    "text": "#e2e8f0",
    "text_dim": "#94a3b8",
    "high": "#22c55e",
    "low": "#64748b",
    "bar_bg": "#1e1e2e",
}


class PinCard(tk.Frame):
    """개별 핀 제어 카드"""

    def __init__(self, parent, pin: int, on_command, **kw):
        super().__init__(parent, bg=COLORS["surface"], padx=10, pady=8, **kw)
        self.pin = pin
        self.on_command = on_command
        self._mode = "input"
        self._digital_state = False
        self._monitoring = False

        self._build_ui()

    def _build_ui(self):
        # 헤더: 핀 번호 + 모드 선택
        header = tk.Frame(self, bg=COLORS["surface"])
        header.pack(fill="x")

        tk.Label(
            header, text=f"PIN {self.pin}", font=("Segoe UI", 11, "bold"),
            bg=COLORS["surface"], fg=COLORS["text"],
        ).pack(side="left")

        self.mode_var = tk.StringVar(value="INPUT")
        mode_menu = ttk.Combobox(
            header, textvariable=self.mode_var,
            values=["INPUT", "OUTPUT", "INPUT_PULLUP"],
            state="readonly", width=12,
        )
        mode_menu.pack(side="right")
        mode_menu.bind("<<ComboboxSelected>>", self._on_mode_change)

        # 제어 영역
        self.control_frame = tk.Frame(self, bg=COLORS["surface"])
        self.control_frame.pack(fill="x", pady=(8, 0))

        # 상태 표시
        self.status_frame = tk.Frame(self, bg=COLORS["surface"])
        self.status_frame.pack(fill="x", pady=(6, 0))

        self.state_label = tk.Label(
            self.status_frame, text="LOW",
            font=("Consolas", 10, "bold"),
            bg=COLORS["surface"], fg=COLORS["low"],
        )
        self.state_label.pack(side="left")

        self.value_label = tk.Label(
            self.status_frame, text="",
            font=("Consolas", 9),
            bg=COLORS["surface"], fg=COLORS["text_dim"],
        )
        self.value_label.pack(side="right")

        self._show_output_controls()

    def _clear_controls(self):
        for w in self.control_frame.winfo_children():
            w.destroy()

    def _show_output_controls(self):
        self._clear_controls()

        btn_frame = tk.Frame(self.control_frame, bg=COLORS["surface"])
        btn_frame.pack(fill="x")

        self.on_btn = tk.Button(
            btn_frame, text="ON", font=("Segoe UI", 9, "bold"),
            bg=COLORS["success"], fg="white", relief="flat",
            activebackground=COLORS["success"],
            command=lambda: self.on_command("digital_write", self.pin, True),
        )
        self.on_btn.pack(side="left", expand=True, fill="x", padx=(0, 2))

        self.off_btn = tk.Button(
            btn_frame, text="OFF", font=("Segoe UI", 9, "bold"),
            bg=COLORS["danger"], fg="white", relief="flat",
            activebackground=COLORS["danger"],
            command=lambda: self.on_command("digital_write", self.pin, False),
        )
        self.off_btn.pack(side="left", expand=True, fill="x", padx=(2, 0))

        # PWM 슬라이더 (PWM 지원 핀만)
        if self.pin in (3, 5, 6, 9, 10, 11):
            slider_frame = tk.Frame(self.control_frame, bg=COLORS["surface"])
            slider_frame.pack(fill="x", pady=(6, 0))

            tk.Label(
                slider_frame, text="PWM", font=("Consolas", 8),
                bg=COLORS["surface"], fg=COLORS["text_dim"],
            ).pack(side="left")

            self.pwm_var = tk.IntVar(value=0)
            self.pwm_label = tk.Label(
                slider_frame, text="0", font=("Consolas", 9),
                bg=COLORS["surface"], fg=COLORS["warning"], width=4,
            )
            self.pwm_label.pack(side="right")

            pwm_slider = ttk.Scale(
                slider_frame, from_=0, to=255, variable=self.pwm_var,
                orient="horizontal",
                command=self._on_pwm_change,
            )
            pwm_slider.pack(side="left", fill="x", expand=True, padx=4)

    def _show_input_controls(self):
        self._clear_controls()

        btn_frame = tk.Frame(self.control_frame, bg=COLORS["surface"])
        btn_frame.pack(fill="x")

        self.monitor_var = tk.BooleanVar(value=False)
        self.monitor_btn = tk.Checkbutton(
            btn_frame, text="모니터링", variable=self.monitor_var,
            font=("Segoe UI", 9), bg=COLORS["surface"], fg=COLORS["text"],
            selectcolor=COLORS["surface2"],
            activebackground=COLORS["surface"],
            command=self._toggle_monitor,
        )
        self.monitor_btn.pack(side="left")

        self.read_btn = tk.Button(
            btn_frame, text="읽기", font=("Segoe UI", 9),
            bg=COLORS["primary"], fg="white", relief="flat",
            activebackground=COLORS["primary_hover"],
            command=lambda: self.on_command("read", self.pin, self._mode),
        )
        self.read_btn.pack(side="right")

    def _show_servo_controls(self):
        self._clear_controls()

        slider_frame = tk.Frame(self.control_frame, bg=COLORS["surface"])
        slider_frame.pack(fill="x")

        self.servo_var = tk.IntVar(value=90)
        self.servo_label = tk.Label(
            slider_frame, text="90°", font=("Consolas", 10, "bold"),
            bg=COLORS["surface"], fg=COLORS["warning"], width=5,
        )
        self.servo_label.pack(side="right")

        servo_slider = ttk.Scale(
            slider_frame, from_=0, to=180, variable=self.servo_var,
            orient="horizontal",
            command=self._on_servo_change,
        )
        servo_slider.pack(side="left", fill="x", expand=True, padx=(0, 4))

    def _on_mode_change(self, _event=None):
        mode = self.mode_var.get().lower()
        self._mode = mode
        self.on_command("pin_mode", self.pin, mode)

        if mode == "output":
            self._show_output_controls()
        elif mode == "servo":
            self._show_servo_controls()
        else:
            self._show_input_controls()

    def _on_pwm_change(self, val):
        v = int(float(val))
        self.pwm_label.config(text=str(v))
        self.on_command("analog_write", self.pin, v)

    def _on_servo_change(self, val):
        v = int(float(val))
        self.servo_label.config(text=f"{v}°")
        self.on_command("servo_write", self.pin, v)

    def _toggle_monitor(self):
        self._monitoring = self.monitor_var.get()

    def update_state(self, digital_val=None, analog_val=None):
        if digital_val is not None:
            self._digital_state = digital_val
            if digital_val:
                self.state_label.config(text="HIGH", fg=COLORS["high"])
            else:
                self.state_label.config(text="LOW", fg=COLORS["low"])
        if analog_val is not None:
            self.value_label.config(text=f"A: {analog_val}")


class ArduinoGUI:
    """아두이노 그래픽 제어 메인 애플리케이션"""

    DIGITAL_PINS = range(2, 14)
    ANALOG_PINS = range(0, 6)
    SERVO_PINS = [3, 5, 6, 9, 10, 11]
    MONITOR_INTERVAL = 0.5

    def __init__(self):
        self.relay: ArduinoRelay | None = None
        self.pin_cards: dict[int, PinCard] = {}
        self._monitor_running = False

        self.root = tk.Tk()
        self.root.title("Arduino Relay Controller")
        self.root.geometry("1100x750")
        self.root.minsize(900, 600)
        self.root.configure(bg=COLORS["bg"])
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        self._setup_styles()
        self._build_ui()
        self._refresh_ports()

    def _setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")

        style.configure(".", background=COLORS["bg"], foreground=COLORS["text"])
        style.configure("TCombobox", fieldbackground=COLORS["surface2"],
                         background=COLORS["surface2"], foreground=COLORS["text"])
        style.map("TCombobox", fieldbackground=[("readonly", COLORS["surface2"])])
        style.configure("Horizontal.TScale", background=COLORS["surface"],
                         troughcolor=COLORS["bar_bg"])

    def _build_ui(self):
        # ── 상단 연결 바 ──
        conn_bar = tk.Frame(self.root, bg=COLORS["surface"], pady=8, padx=12)
        conn_bar.pack(fill="x")

        tk.Label(
            conn_bar, text="🔌", font=("Segoe UI", 14),
            bg=COLORS["surface"],
        ).pack(side="left")

        tk.Label(
            conn_bar, text="Arduino Relay", font=("Segoe UI", 13, "bold"),
            bg=COLORS["surface"], fg=COLORS["text"],
        ).pack(side="left", padx=(4, 16))

        tk.Label(
            conn_bar, text="포트:", font=("Segoe UI", 9),
            bg=COLORS["surface"], fg=COLORS["text_dim"],
        ).pack(side="left")

        self.port_var = tk.StringVar()
        self.port_combo = ttk.Combobox(
            conn_bar, textvariable=self.port_var,
            values=[], state="readonly", width=14,
        )
        self.port_combo.pack(side="left", padx=(4, 4))

        self.refresh_btn = tk.Button(
            conn_bar, text="↻", font=("Segoe UI", 10),
            bg=COLORS["surface2"], fg=COLORS["text"],
            relief="flat", width=3,
            command=self._refresh_ports,
        )
        self.refresh_btn.pack(side="left", padx=(0, 12))

        self.connect_btn = tk.Button(
            conn_bar, text="연결", font=("Segoe UI", 10, "bold"),
            bg=COLORS["primary"], fg="white", relief="flat",
            activebackground=COLORS["primary_hover"],
            padx=16, command=self._toggle_connection,
        )
        self.connect_btn.pack(side="left")

        self.status_indicator = tk.Label(
            conn_bar, text=" ● 연결 안됨", font=("Segoe UI", 9),
            bg=COLORS["surface"], fg=COLORS["danger"],
        )
        self.status_indicator.pack(side="left", padx=(12, 0))

        # 모니터링 토글
        self.monitor_all_var = tk.BooleanVar(value=False)
        monitor_check = tk.Checkbutton(
            conn_bar, text="자동 모니터링", variable=self.monitor_all_var,
            font=("Segoe UI", 9), bg=COLORS["surface"], fg=COLORS["text"],
            selectcolor=COLORS["surface2"],
            activebackground=COLORS["surface"],
            command=self._toggle_monitor_all,
        )
        monitor_check.pack(side="right")

        # ── 메인 콘텐츠 영역 ──
        content = tk.Frame(self.root, bg=COLORS["bg"])
        content.pack(fill="both", expand=True, padx=8, pady=8)

        # 좌측: 디지털 핀
        left_frame = tk.Frame(content, bg=COLORS["bg"])
        left_frame.pack(side="left", fill="both", expand=True)

        tk.Label(
            left_frame, text="Digital Pins", font=("Segoe UI", 11, "bold"),
            bg=COLORS["bg"], fg=COLORS["text"],
        ).pack(anchor="w", padx=4)

        # 스크롤 가능한 캔버스
        canvas = tk.Canvas(left_frame, bg=COLORS["bg"], highlightthickness=0)
        scrollbar = ttk.Scrollbar(left_frame, orient="vertical", command=canvas.yview)
        self.digital_scroll_frame = tk.Frame(canvas, bg=COLORS["bg"])

        self.digital_scroll_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all")),
        )
        canvas.create_window((0, 0), window=self.digital_scroll_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="left", fill="y")

        for pin in self.DIGITAL_PINS:
            card = PinCard(self.digital_scroll_frame, pin, self._execute_command)
            card.pack(fill="x", pady=3, padx=2)
            self.pin_cards[f"d{pin}"] = card

        # 우측: 아날로그 핀 + 서보
        right_frame = tk.Frame(content, bg=COLORS["bg"], width=320)
        right_frame.pack(side="right", fill="y", padx=(8, 0))
        right_frame.pack_propagate(False)

        # 아날로그 핀
        tk.Label(
            right_frame, text="Analog Pins", font=("Segoe UI", 11, "bold"),
            bg=COLORS["bg"], fg=COLORS["text"],
        ).pack(anchor="w", padx=4)

        for pin in self.ANALOG_PINS:
            card = PinCard(right_frame, f"A{pin}", self._execute_command)
            card.pack(fill="x", pady=3, padx=2)
            card.mode_var.set("INPUT")
            card._show_input_controls()
            self.pin_cards[f"a{pin}"] = card

        # 서보모터
        tk.Label(
            right_frame, text="Servo Motors", font=("Segoe UI", 11, "bold"),
            bg=COLORS["bg"], fg=COLORS["text"],
        ).pack(anchor="w", padx=4, pady=(12, 0))

        for pin in self.SERVO_PINS:
            card = PinCard(right_frame, pin, self._execute_command)
            card.pack(fill="x", pady=3, padx=2)
            card.mode_var.set("SERVO")
            card._show_servo_controls()
            self.pin_cards[f"s{pin}"] = card

        # ── 하단 로그 ──
        log_frame = tk.Frame(self.root, bg=COLORS["surface"], height=140)
        log_frame.pack(fill="x", padx=8, pady=(0, 8))
        log_frame.pack_propagate(False)

        log_header = tk.Frame(log_frame, bg=COLORS["surface"])
        log_header.pack(fill="x", padx=8, pady=(4, 0))

        tk.Label(
            log_header, text="Log", font=("Segoe UI", 10, "bold"),
            bg=COLORS["surface"], fg=COLORS["text"],
        ).pack(side="left")

        tk.Button(
            log_header, text="지우기", font=("Segoe UI", 8),
            bg=COLORS["surface2"], fg=COLORS["text_dim"],
            relief="flat", command=self._clear_log,
        ).pack(side="right")

        self.log_text = tk.Text(
            log_frame, bg=COLORS["bg"], fg=COLORS["text_dim"],
            font=("Consolas", 9), relief="flat",
            insertbackground=COLORS["text"], state="disabled",
            wrap="word",
        )
        self.log_text.pack(fill="both", expand=True, padx=8, pady=(4, 8))

    def _log(self, msg: str, level: str = "info"):
        self.log_text.config(state="normal")
        ts = time.strftime("%H:%M:%S")
        color_map = {"info": COLORS["text_dim"], "ok": COLORS["success"],
                     "error": COLORS["danger"], "warn": COLORS["warning"]}
        tag = f"t_{level}"
        self.log_text.tag_configure(tag, foreground=color_map.get(level, COLORS["text_dim"]))
        self.log_text.insert("end", f"[{ts}] {msg}\n", tag)
        self.log_text.see("end")
        self.log_text.config(state="disabled")

    def _clear_log(self):
        self.log_text.config(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.config(state="disabled")

    def _refresh_ports(self):
        ports = ArduinoRelay.list_ports()
        self.port_combo["values"] = ports
        if ports:
            self.port_combo.current(0)
        self._log(f"포트 스캔: {ports if ports else '없음'}")

    def _toggle_connection(self):
        if self.relay:
            self._disconnect()
        else:
            self._connect()

    def _connect(self):
        port = self.port_var.get()
        if not port:
            messagebox.showwarning("경고", "포트를 선택하세요.")
            return

        self.connect_btn.config(text="연결 중...", state="disabled")
        self._log(f"연결 시도: {port}")
        self.root.update()

        def do_connect():
            try:
                self.relay = ArduinoRelay(port)
                self.root.after(0, self._on_connected)
            except ArduinoError as e:
                self.root.after(0, lambda: self._on_connect_failed(str(e)))

        threading.Thread(target=do_connect, daemon=True).start()

    def _on_connected(self):
        self._log(f"연결 성공: {self.relay}", "ok")
        self.connect_btn.config(text="연결 끊기", state="normal",
                                 bg=COLORS["danger"])
        self.status_indicator.config(text=" ● 연결됨", fg=COLORS["success"])
        self.port_combo.config(state="disabled")
        self.refresh_btn.config(state="disabled")

        # 모든 핀 초기 모드 설정
        for pin in self.DIGITAL_PINS:
            self._execute_command("pin_mode", pin, "output")

    def _on_connect_failed(self, error: str):
        self._log(f"연결 실패: {error}", "error")
        self.connect_btn.config(text="연결", state="normal")
        self.relay = None
        messagebox.showerror("연결 실패", error)

    def _disconnect(self):
        self._monitor_running = False
        if self.relay:
            self.relay.close()
            self.relay = None
        self.connect_btn.config(text="연결", state="normal",
                                 bg=COLORS["primary"])
        self.status_indicator.config(text=" ● 연결 안됨", fg=COLORS["danger"])
        self.port_combo.config(state="readonly")
        self.refresh_btn.config(state="normal")
        self._log("연결 종료", "warn")

    def _execute_command(self, action: str, pin, value=None):
        if not self.relay:
            self._log("명령 무시: 연결되지 않음", "warn")
            return

        def do():
            try:
                if action == "pin_mode":
                    self.relay.pin_mode(pin, value)
                    self._log(f"핀 {pin} 모드 설정: {value}", "ok")
                elif action == "digital_write":
                    self.relay.digital_write(pin, value)
                    self._log(f"핀 {pin} 디지털 출력: {'HIGH' if value else 'LOW'}", "ok")
                    key = f"d{pin}" if isinstance(pin, int) and pin < 14 else None
                    if key and key in self.pin_cards:
                        self.root.after(0, lambda: self.pin_cards[key].update_state(digital_val=value))
                elif action == "analog_write":
                    self.relay.analog_write(pin, value)
                    self._log(f"핀 {pin} PWM 출력: {value}", "ok")
                elif action == "servo_write":
                    self.relay.servo_write(pin, value)
                    self._log(f"서보 핀 {pin} 각도: {value}°", "ok")
                elif action == "read":
                    is_analog = value != "output"
                    if is_analog:
                        val = self.relay.analog_read(pin)
                        self._log(f"핀 {pin} 아날로그 읽기: {val}", "ok")
                        key = f"a{pin}" if isinstance(pin, str) else f"d{pin}"
                        if key in self.pin_cards:
                            self.root.after(0, lambda v=val: self.pin_cards[key].update_state(analog_val=v))
                    else:
                        val = self.relay.digital_read(pin)
                        self._log(f"핀 {pin} 디지털 읽기: {'HIGH' if val else 'LOW'}", "ok")
            except ArduinoError as e:
                self._log(f"오류: {e}", "error")

        threading.Thread(target=do, daemon=True).start()

    def _toggle_monitor_all(self):
        if self.monitor_all_var.get() and self.relay:
            self._monitor_running = True
            threading.Thread(target=self._monitor_loop, daemon=True).start()
        else:
            self._monitor_running = False

    def _monitor_loop(self):
        while self._monitor_running and self.relay:
            # 모니터링 활성화된 핀만 읽기
            for key, card in self.pin_cards.items():
                if not self._monitor_running or not self.relay:
                    break
                if card._monitoring:
                    try:
                        if key.startswith("a"):
                            pin_num = int(str(card.pin).replace("A", ""))
                            val = self.relay.analog_read(pin_num)
                            self.root.after(0, lambda c=card, v=val: c.update_state(analog_val=v))
                        else:
                            val = self.relay.digital_read(card.pin)
                            self.root.after(0, lambda c=card, v=val: c.update_state(digital_val=v))
                    except ArduinoError:
                        pass
            time.sleep(self.MONITOR_INTERVAL)

    def _on_close(self):
        self._monitor_running = False
        if self.relay:
            self.relay.close()
        self.root.destroy()

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    app = ArduinoGUI()
    app.run()
