#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
凸轮曲线生成器 v3.0 - 明亮多彩版
Cam Curve Generator - Bright & Colorful Edition
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import matplotlib

matplotlib.use('TkAgg')
import json
import os
from datetime import datetime
import csv


class Theme:
    # 明亮背景
    BG_WHITE = "#ffffff"
    BG_LIGHT = "#f8f9fa"
    BG_GRAY = "#e9ecef"
    BG_CARD = "#ffffff"

    # 边框
    BORDER = "#dee2e6"
    BORDER_LIGHT = "#e9ecef"

    # 文字
    TEXT_PRIMARY = "#212529"
    TEXT_SECONDARY = "#495057"
    TEXT_MUTED = "#6c757d"

    # 多彩强调色
    BLUE = "#0d6efd"
    GREEN = "#198754"
    CYAN = "#0dcaf0"
    YELLOW = "#ffc107"
    ORANGE = "#fd7e14"
    RED = "#dc3545"
    PURPLE = "#6f42c1"
    PINK = "#d63384"
    TEAL = "#20c997"

    # 浅色背景版本
    BLUE_LIGHT = "#cfe2ff"
    GREEN_LIGHT = "#d1e7dd"
    CYAN_LIGHT = "#cff4fc"
    YELLOW_LIGHT = "#fff3cd"
    ORANGE_LIGHT = "#ffe5d0"
    RED_LIGHT = "#f8d7da"
    PURPLE_LIGHT = "#e2d9f3"
    PINK_LIGHT = "#f7d6e6"
    TEAL_LIGHT = "#d2f4ea"

    # 图表颜色
    CHART_COLORS = {
        'displacement': "#0d6efd",  # 蓝色
        'velocity': "#198754",  # 绿色
        'acceleration': "#dc3545",  # 红色
        'pressure_angle': "#fd7e14",  # 橙色
        'force': "#6f42c1"  # 紫色
    }

    CHART_BG = {
        'displacement': "#cfe2ff",
        'velocity': "#d1e7dd",
        'acceleration': "#f8d7da",
        'pressure_angle': "#ffe5d0",
        'force': "#e2d9f3"
    }


plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False


class CamCurveCalculator:
    @staticmethod
    def sine(theta, h, beta):
        s = theta / beta
        if s < 0 or s > 1: return 0, 0, 0
        disp = h * (s - np.sin(2 * np.pi * s) / (2 * np.pi))
        vel = h / beta * (1 - np.cos(2 * np.pi * s))
        acc = h / (beta ** 2) * 2 * np.pi * np.sin(2 * np.pi * s)
        return disp, vel, acc

    @staticmethod
    def constant(theta, h, beta):
        s = theta / beta
        if s < 0 or s > 1: return 0, 0, 0
        return h * s, h / beta, 0

    @staticmethod
    def modified_sine(theta, h, beta, b1=0.125, b2=0.75):
        s = theta / beta
        if s < 0 or s > 1: return 0, 0, 0
        b3 = 1 - b1 - b2
        if b1 <= 0 or b2 <= 0 or b3 <= 0: return 0, 0, 0

        k = 1 / (1 - 1 / (2 * np.pi) + b2 / (2 * b1))

        if s <= b1:
            phi = np.pi * s / b1
            disp = h * k * (s - b1 * np.sin(phi) / np.pi)
            vel = h / beta * k * (1 - np.cos(phi))
            acc = h / (beta ** 2) * k * np.pi / b1 * np.sin(phi)
        elif s <= b1 + b2:
            s2 = s - b1
            s1_end = h * k * b1
            v_max = h / beta * k * 2
            disp = s1_end + v_max * beta * s2
            vel = v_max
            acc = 0
        else:
            s3 = 1 - s
            phi = np.pi * s3 / b3
            disp = h * (1 - k * (s3 - b3 * np.sin(phi) / np.pi))
            vel = h / beta * k * (1 - np.cos(phi))
            acc = -h / (beta ** 2) * k * np.pi / b3 * np.sin(phi)
        return disp, vel, acc


def calc_pressure_angle(vel, base_r, disp, draft, cam_type):
    eff_r = base_r if cam_type == 'face' else base_r + disp
    if eff_r <= 0: eff_r = 0.001
    return np.degrees(np.arctan2(abs(vel), eff_r)) + draft


def calc_forces(Fn, pa, mu, ftype, cone_ang=0):
    alpha, gamma = np.radians(pa), np.radians(cone_ang)
    if ftype == 'roller':
        Fr = Fn * np.sin(alpha)
        Ft = Fn * np.cos(alpha)
        Ff = mu * Fn
        Ftot = np.sqrt(Fr ** 2 + (Ft + Ff) ** 2)
    else:
        eff = alpha + gamma
        Fr = Fn * np.sin(eff)
        Ft = Fn * np.cos(eff)
        Ff = mu * Fn / max(np.cos(gamma), 0.01)
        Ftot = np.sqrt(Fr ** 2 + Ft ** 2 + Ff ** 2)
    return Fr, Ft, Ff, Ftot


class ModernScale(tk.Frame):
    def __init__(self, parent, label, variable, from_, to, resolution=1, command=None, unit="", color=None):
        super().__init__(parent, bg=Theme.BG_WHITE)
        self.variable, self.from_, self.to = variable, from_, to
        self.resolution, self.command, self.unit = resolution, command, unit
        self.color = color or Theme.BLUE

        lf = tk.Frame(self, bg=Theme.BG_WHITE)
        lf.pack(fill=tk.X, pady=(0, 4))
        tk.Label(lf, text=label, bg=Theme.BG_WHITE, fg=Theme.TEXT_SECONDARY, font=('Segoe UI', 9)).pack(side=tk.LEFT)

        self.entry_var = tk.StringVar(value=str(variable.get()))
        ef = tk.Frame(lf, bg=self.color, padx=1, pady=1)
        ef.pack(side=tk.RIGHT)
        self.entry = tk.Entry(ef, textvariable=self.entry_var, width=8, bg=Theme.BG_WHITE,
                              fg=self.color, insertbackground=self.color,
                              relief=tk.FLAT, font=('Consolas', 10), justify=tk.RIGHT)
        self.entry.pack()
        self.entry.bind('<Return>', self.on_entry)
        self.entry.bind('<FocusOut>', self.on_entry)

        if unit:
            tk.Label(lf, text=unit, bg=Theme.BG_WHITE, fg=Theme.TEXT_MUTED, font=('Segoe UI', 9)).pack(side=tk.RIGHT,
                                                                                                       padx=(0, 5))

        # 自定义滑块样式
        style = ttk.Style()
        style_name = f'Color.{id(self)}.Horizontal.TScale'
        style.configure(style_name, background=Theme.BG_WHITE, troughcolor=Theme.BG_GRAY)

        self.scale = ttk.Scale(self, from_=from_, to=to, variable=variable, orient=tk.HORIZONTAL,
                               command=self.on_scale, style=style_name)
        self.scale.pack(fill=tk.X, pady=(0, 8))
        variable.trace_add('write', self.on_var)

    def on_scale(self, val):
        v = round(float(val) / self.resolution) * self.resolution
        self.variable.set(v)
        self.entry_var.set(f"{v:.4g}")
        if self.command: self.command()

    def on_entry(self, e=None):
        try:
            v = float(self.entry_var.get())
            v = max(self.from_, min(self.to, v))
            self.variable.set(v)
            if self.command: self.command()
        except:
            self.entry_var.set(str(self.variable.get()))

    def on_var(self, *args):
        self.entry_var.set(f"{self.variable.get():.4g}")


class ColorButton(tk.Canvas):
    """彩色圆角按钮"""

    def __init__(self, parent, text, command=None, bg_color=None, fg_color="white", width=120, height=36):
        super().__init__(parent, width=width, height=height, bg=parent.cget('bg'), highlightthickness=0)
        self.command = command
        self.bg_color = bg_color or Theme.BLUE
        self.fg_color = fg_color
        self.text = text
        self.width = width
        self.height = height

        self.draw(self.bg_color)

        self.bind("<Enter>", self.on_enter)
        self.bind("<Leave>", self.on_leave)
        self.bind("<Button-1>", self.on_click)

    def draw(self, color):
        self.delete("all")
        r = 8
        w, h = self.width, self.height
        # 圆角矩形
        self.create_arc(0, 0, r * 2, r * 2, start=90, extent=90, fill=color, outline=color)
        self.create_arc(w - r * 2, 0, w, r * 2, start=0, extent=90, fill=color, outline=color)
        self.create_arc(0, h - r * 2, r * 2, h, start=180, extent=90, fill=color, outline=color)
        self.create_arc(w - r * 2, h - r * 2, w, h, start=270, extent=90, fill=color, outline=color)
        self.create_rectangle(r, 0, w - r, h, fill=color, outline=color)
        self.create_rectangle(0, r, w, h - r, fill=color, outline=color)
        # 文字
        self.create_text(w // 2, h // 2, text=self.text, fill=self.fg_color, font=('Segoe UI', 10, 'bold'))

    def on_enter(self, e):
        # 悬停时变亮
        self.draw(self.lighten_color(self.bg_color))

    def on_leave(self, e):
        self.draw(self.bg_color)

    def on_click(self, e):
        if self.command:
            self.command()

    def lighten_color(self, color):
        """使颜色变亮"""
        r = int(color[1:3], 16)
        g = int(color[3:5], 16)
        b = int(color[5:7], 16)
        factor = 1.15
        r = min(255, int(r * factor))
        g = min(255, int(g * factor))
        b = min(255, int(b * factor))
        return f"#{r:02x}{g:02x}{b:02x}"


class CamCurveGenerator:
    def __init__(self, root):
        self.root = root
        self.root.title("凸轮曲线生成器 v3.0")
        self.root.geometry("1500x950")
        self.root.configure(bg=Theme.BG_LIGHT)

        self.config_file = os.path.join(os.path.expanduser("~"), ".cam_curve_configs.json")
        self.configure_styles()
        self.init_params()
        self.create_ui()
        self.calculate_and_plot()

    def configure_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('TFrame', background=Theme.BG_WHITE)
        style.configure('TLabel', background=Theme.BG_WHITE, foreground=Theme.TEXT_PRIMARY)
        style.configure('TNotebook', background=Theme.BG_LIGHT)
        style.configure('TNotebook.Tab', background=Theme.BG_GRAY, foreground=Theme.TEXT_SECONDARY,
                        padding=[20, 10], font=('Segoe UI', 10))
        style.map('TNotebook.Tab',
                  background=[('selected', Theme.BG_WHITE)],
                  foreground=[('selected', Theme.BLUE)])
        style.configure('TPanedwindow', background=Theme.BG_GRAY)
        style.configure('TScrollbar', background=Theme.BG_GRAY, troughcolor=Theme.BG_LIGHT)

    def init_params(self):
        self.cam_type = tk.StringVar(value='face')
        self.curve_type = tk.StringVar(value='sine')
        self.follower_type = tk.StringVar(value='roller')
        self.lift = tk.DoubleVar(value=10.0)
        self.rotation_angle = tk.DoubleVar(value=120.0)
        self.base_radius = tk.DoubleVar(value=50.0)
        self.draft_angle = tk.DoubleVar(value=2.0)
        self.normal_force = tk.DoubleVar(value=100.0)
        self.friction_coef = tk.DoubleVar(value=0.1)
        self.cone_angle = tk.DoubleVar(value=15.0)
        self.resolution = tk.IntVar(value=360)
        self.mod_b1 = tk.DoubleVar(value=0.125)
        self.mod_b2 = tk.DoubleVar(value=0.75)
        self.current_chart = tk.StringVar(value='displacement')
        self.cursor_enabled = tk.BooleanVar(value=True)
        self.curve_data = None
        self.cursor_items = []

        self.axis_auto = {k: tk.BooleanVar(value=True) for k in
                          ['displacement', 'velocity', 'acceleration', 'pressure_angle', 'force']}
        self.axis_min = {k: tk.DoubleVar(value=0) for k in self.axis_auto}
        self.axis_max = {k: tk.DoubleVar(value=100) for k in self.axis_auto}
        self.saved_configs = self.load_configs()

    def create_ui(self):
        # 彩色标题栏
        tf = tk.Frame(self.root, bg=Theme.BLUE, height=60)
        tf.pack(fill=tk.X)
        tf.pack_propagate(False)

        title_inner = tk.Frame(tf, bg=Theme.BLUE)
        title_inner.pack(pady=12, padx=20, anchor=tk.W)

        # 彩色图标
        icon = tk.Canvas(title_inner, width=36, height=36, bg=Theme.BLUE, highlightthickness=0)
        icon.pack(side=tk.LEFT, padx=(0, 12))
        icon.create_oval(3, 3, 33, 33, outline="white", width=3)
        icon.create_arc(8, 8, 28, 28, start=30, extent=300, outline=Theme.CYAN, width=2, style=tk.ARC)

        tk.Label(title_inner, text="凸轮曲线生成器", bg=Theme.BLUE, fg="white",
                 font=('Microsoft YaHei', 16, 'bold')).pack(side=tk.LEFT)
        tk.Label(title_inner, text="  Cam Curve Generator v3.0", bg=Theme.BLUE, fg=Theme.CYAN_LIGHT,
                 font=('Segoe UI', 10)).pack(side=tk.LEFT)

        # Main PanedWindow
        self.paned = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        self.paned.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Left panel with shadow effect
        left_container = tk.Frame(self.paned, bg=Theme.BG_LIGHT)
        self.left_frame = tk.Frame(left_container, bg=Theme.BG_WHITE, width=420)
        self.left_frame.pack(fill=tk.BOTH, expand=True, padx=(0, 2), pady=2)
        self.paned.add(left_container, weight=0)

        # Right panel
        self.right_frame = tk.Frame(self.paned, bg=Theme.BG_LIGHT)
        self.paned.add(self.right_frame, weight=1)

        self.create_left_panel()
        self.create_right_panel()

    def create_left_panel(self):
        nb = ttk.Notebook(self.left_frame)
        nb.pack(fill=tk.BOTH, expand=True)

        # Params tab
        params_tab = tk.Frame(nb, bg=Theme.BG_WHITE)
        nb.add(params_tab, text="  ⚙ 参数设置  ")
        self.create_params_content(params_tab)

        # Config tab
        config_tab = tk.Frame(nb, bg=Theme.BG_WHITE)
        nb.add(config_tab, text="  💾 配置管理  ")
        self.create_config_content(config_tab)

        # Formula tab
        formula_tab = tk.Frame(nb, bg=Theme.BG_WHITE)
        nb.add(formula_tab, text="  📐 公式说明  ")
        self.create_formula_content(formula_tab)

    def create_section(self, parent, title, color, icon=""):
        f = tk.Frame(parent, bg=Theme.BG_WHITE, pady=10, padx=15)
        f.pack(fill=tk.X)

        # 彩色标题条
        tf = tk.Frame(f, bg=Theme.BG_WHITE)
        tf.pack(fill=tk.X, pady=(0, 10))

        # 彩色圆点
        dot = tk.Canvas(tf, width=12, height=12, bg=Theme.BG_WHITE, highlightthickness=0)
        dot.pack(side=tk.LEFT, padx=(0, 8))
        dot.create_oval(2, 2, 10, 10, fill=color, outline=color)

        tk.Label(tf, text=f"{icon} {title}" if icon else title, bg=Theme.BG_WHITE, fg=color,
                 font=('Segoe UI', 11, 'bold')).pack(side=tk.LEFT)

        # 分隔线
        sep = tk.Frame(f, bg=color, height=2)
        sep.pack(fill=tk.X, pady=(0, 10))

        c = tk.Frame(f, bg=Theme.BG_WHITE)
        c.pack(fill=tk.X)
        return c

    def create_params_content(self, parent):
        canvas = tk.Canvas(parent, bg=Theme.BG_WHITE, highlightthickness=0)
        sb = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
        sf = tk.Frame(canvas, bg=Theme.BG_WHITE)
        sf.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=sf, anchor="nw")
        canvas.configure(yscrollcommand=sb.set)
        canvas.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(int(-1 * (e.delta / 120)), "units"))
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Cam type - 蓝色主题
        sec = self.create_section(sf, "凸轮类型", Theme.BLUE, "🔧")
        for v, t in [('face', '端面凸轮 (Face Cam)'), ('radial', '径向凸轮 (Radial Cam)')]:
            rb = tk.Radiobutton(sec, text=t, variable=self.cam_type, value=v,
                                bg=Theme.BG_WHITE, fg=Theme.TEXT_PRIMARY,
                                selectcolor=Theme.BLUE_LIGHT, activebackground=Theme.BLUE_LIGHT,
                                font=('Segoe UI', 10), command=self.calculate_and_plot,
                                highlightthickness=0)
            rb.pack(anchor=tk.W, pady=3)

        # Curve type - 绿色主题
        sec = self.create_section(sf, "运动规律", Theme.GREEN, "📈")
        for v, t in [('sine', '正弦运动 (Sine)'), ('constant', '等速运动 (Constant)'),
                     ('modifiedSine', '修正正弦 (Modified Sine)')]:
            rb = tk.Radiobutton(sec, text=t, variable=self.curve_type, value=v,
                                bg=Theme.BG_WHITE, fg=Theme.TEXT_PRIMARY,
                                selectcolor=Theme.GREEN_LIGHT, activebackground=Theme.GREEN_LIGHT,
                                font=('Segoe UI', 10), command=self.on_curve_change,
                                highlightthickness=0)
            rb.pack(anchor=tk.W, pady=3)

        # 修正正弦参数框
        self.mod_frame = tk.Frame(sec, bg=Theme.YELLOW_LIGHT, padx=12, pady=10)

        tk.Label(self.mod_frame, text="🎚 修正正弦参数", bg=Theme.YELLOW_LIGHT, fg=Theme.ORANGE,
                 font=('Segoe UI', 10, 'bold')).pack(anchor=tk.W, pady=(0, 8))

        inner = tk.Frame(self.mod_frame, bg=Theme.BG_WHITE, padx=10, pady=8)
        inner.pack(fill=tk.X)
        ModernScale(inner, "β₁ (加速段)", self.mod_b1, 0.05, 0.3, 0.005, self.calculate_and_plot,
                    color=Theme.ORANGE).pack(fill=tk.X)
        ModernScale(inner, "β₂ (匀速段)", self.mod_b2, 0.4, 0.9, 0.01, self.calculate_and_plot,
                    color=Theme.ORANGE).pack(fill=tk.X)

        tip = tk.Label(self.mod_frame, text="💡 β₃=1-β₁-β₂  推荐配置: 0.125 / 0.75 / 0.125",
                       bg=Theme.YELLOW_LIGHT, fg=Theme.TEXT_MUTED, font=('Segoe UI', 9))
        tip.pack(anchor=tk.W, pady=(5, 0))

        # Follower type - 紫色主题
        sec = self.create_section(sf, "从动件类型", Theme.PURPLE, "⚡")
        for v, t in [('roller', '滚子从动件 (Roller)'), ('cone', '锥形从动件 (Cone)')]:
            rb = tk.Radiobutton(sec, text=t, variable=self.follower_type, value=v,
                                bg=Theme.BG_WHITE, fg=Theme.TEXT_PRIMARY,
                                selectcolor=Theme.PURPLE_LIGHT, activebackground=Theme.PURPLE_LIGHT,
                                font=('Segoe UI', 10), command=self.on_follower_change,
                                highlightthickness=0)
            rb.pack(anchor=tk.W, pady=3)
        self.cone_widget = ModernScale(sec, "锥角", self.cone_angle, 0, 45, 1, self.calculate_and_plot, "°",
                                       Theme.PURPLE)

        # Geometry - 青色主题
        sec = self.create_section(sf, "几何参数", Theme.CYAN, "📏")
        ModernScale(sec, "升程", self.lift, 0.1, 100, 0.1, self.calculate_and_plot, "mm", Theme.CYAN).pack(fill=tk.X)
        ModernScale(sec, "旋转角度", self.rotation_angle, 1, 360, 1, self.calculate_and_plot, "°", Theme.CYAN).pack(
            fill=tk.X)
        ModernScale(sec, "基圆半径", self.base_radius, 10, 500, 1, self.calculate_and_plot, "mm", Theme.CYAN).pack(
            fill=tk.X)
        ModernScale(sec, "拔模角", self.draft_angle, 0, 15, 0.5, self.calculate_and_plot, "°", Theme.CYAN).pack(
            fill=tk.X)

        # Force - 红色主题
        sec = self.create_section(sf, "力学参数", Theme.RED, "💪")
        ModernScale(sec, "正压力", self.normal_force, 1, 10000, 1, self.calculate_and_plot, "N", Theme.RED).pack(
            fill=tk.X)
        ModernScale(sec, "摩擦系数", self.friction_coef, 0, 1, 0.01, self.calculate_and_plot, color=Theme.RED).pack(
            fill=tk.X)

        # Calc settings - 灰色主题
        sec = self.create_section(sf, "计算设置", Theme.TEXT_MUTED, "⚙")
        ModernScale(sec, "数据点数", self.resolution, 36, 720, 36, self.calculate_and_plot, "点",
                    Theme.TEXT_MUTED).pack(fill=tk.X)

        # Export buttons
        ef = tk.Frame(sf, bg=Theme.BG_WHITE, pady=20, padx=15)
        ef.pack(fill=tk.X)

        tk.Label(ef, text="📤 数据导出", bg=Theme.BG_WHITE, fg=Theme.TEXT_PRIMARY,
                 font=('Segoe UI', 11, 'bold')).pack(anchor=tk.W, pady=(0, 10))

        bf = tk.Frame(ef, bg=Theme.BG_WHITE)
        bf.pack(fill=tk.X)
        ColorButton(bf, "📊 导出 CSV", lambda: self.export_data('csv'), Theme.BLUE).pack(side=tk.LEFT, padx=(0, 10))
        ColorButton(bf, "📗 导出 Excel", lambda: self.export_data('excel'), Theme.GREEN).pack(side=tk.LEFT)

    def create_config_content(self, parent):
        mf = tk.Frame(parent, bg=Theme.BG_WHITE, padx=15, pady=15)
        mf.pack(fill=tk.BOTH, expand=True)

        # Save section
        sec = self.create_section(mf, "保存当前配置", Theme.GREEN, "💾")
        sf = tk.Frame(sec, bg=Theme.BG_WHITE)
        sf.pack(fill=tk.X, pady=5)

        ef = tk.Frame(sf, bg=Theme.GREEN, padx=2, pady=2)
        ef.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.config_name_var = tk.StringVar()
        tk.Entry(ef, textvariable=self.config_name_var, bg=Theme.BG_WHITE, fg=Theme.TEXT_PRIMARY,
                 insertbackground=Theme.GREEN, font=('Segoe UI', 10), relief=tk.FLAT).pack(fill=tk.X, ipady=6)

        ColorButton(sf, "保存", self.save_config, Theme.GREEN, width=80).pack(side=tk.RIGHT, padx=(10, 0))

        # List section
        sec = self.create_section(mf, "已保存配置", Theme.BLUE, "📂")

        lf = tk.Frame(sec, bg=Theme.BORDER, padx=1, pady=1)
        lf.pack(fill=tk.BOTH, expand=True)
        self.config_listbox = tk.Listbox(lf, bg=Theme.BG_WHITE, fg=Theme.TEXT_PRIMARY, font=('Consolas', 10),
                                         relief=tk.FLAT, selectbackground=Theme.BLUE, selectforeground="white",
                                         height=10, highlightthickness=0)
        self.config_listbox.pack(fill=tk.BOTH, expand=True)
        self.update_config_listbox()

        bf = tk.Frame(sec, bg=Theme.BG_WHITE)
        bf.pack(fill=tk.X, pady=(15, 0))
        ColorButton(bf, "加载", self.load_selected_config, Theme.BLUE, width=70).pack(side=tk.LEFT, padx=2)
        ColorButton(bf, "删除", self.delete_selected_config, Theme.RED, width=70).pack(side=tk.LEFT, padx=2)
        ColorButton(bf, "导出全部", self.export_configs, Theme.PURPLE, width=90).pack(side=tk.LEFT, padx=2)
        ColorButton(bf, "导入", self.import_configs, Theme.TEAL, width=70).pack(side=tk.LEFT, padx=2)

    def create_formula_content(self, parent):
        canvas = tk.Canvas(parent, bg=Theme.BG_WHITE, highlightthickness=0)
        sb = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
        sf = tk.Frame(canvas, bg=Theme.BG_WHITE)
        sf.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=sf, anchor="nw")
        canvas.configure(yscrollcommand=sb.set)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        formulas = [
            ("正弦运动规律", Theme.BLUE, Theme.BLUE_LIGHT, "🌊", [
                ("位移", "s = h·[θ/β - sin(2πθ/β)/(2π)]"),
                ("速度", "v = (h/β)·[1 - cos(2πθ/β)]"),
                ("加速度", "a = (2πh/β²)·sin(2πθ/β)")
            ], "✅ 无刚性冲击  ⚠️ 有柔性冲击  📌 适用于中高速场合"),

            ("等速运动规律", Theme.ORANGE, Theme.ORANGE_LIGHT, "➡️", [
                ("位移", "s = h·(θ/β)"),
                ("速度", "v = h/β (常数)"),
                ("加速度", "a = 0 (段内), ±∞ (端点)")
            ], "❌ 有刚性冲击  📌 仅适用于低速场合"),

            ("修正正弦运动规律", Theme.GREEN, Theme.GREEN_LIGHT, "✨", [
                ("段落划分", "β₁(加速) + β₂(匀速) + β₃(减速) = 1"),
                ("归一化系数", "k = 1/[1-1/(2π)+β₂/(2β₁)]"),
                ("特点", "三段拼接实现平滑过渡")
            ], "✅ 无刚性冲击  ✅ 无柔性冲击  📌 适用于高速精密场合"),

            ("压力角计算", Theme.PURPLE, Theme.PURPLE_LIGHT, "📐", [
                ("端面凸轮", "α = arctan(|v|/R) + α_draft"),
                ("径向凸轮", "α = arctan(|v|/(R₀+s)) + α_draft"),
                ("设计准则", "推程压力角 ≤ 30°~35°")
            ], "💡 压力角反映传动效率，过大会导致磨损加剧"),

            ("力分析计算", Theme.RED, Theme.RED_LIGHT, "💪", [
                ("径向力", "Fr = Fn·sin(α)"),
                ("切向力", "Ft = Fn·cos(α)"),
                ("摩擦力", "Ff = μ·Fn"),
                ("合力", "F = √(Fr²+(Ft+Ff)²)")
            ], "💡 用于评估凸轮机构受力状态和寿命")
        ]

        for title, color, bg_color, icon, items, tip in formulas:
            f = tk.Frame(sf, bg=bg_color, padx=15, pady=15)
            f.pack(fill=tk.X, padx=15, pady=8)

            # 标题
            tf = tk.Frame(f, bg=bg_color)
            tf.pack(fill=tk.X, pady=(0, 10))
            tk.Label(tf, text=f"{icon} {title}", bg=bg_color, fg=color, font=('Segoe UI', 12, 'bold')).pack(
                side=tk.LEFT)

            # 公式框
            ff = tk.Frame(f, bg=Theme.BG_WHITE, padx=12, pady=10)
            ff.pack(fill=tk.X)
            for name, formula in items:
                row = tk.Frame(ff, bg=Theme.BG_WHITE)
                row.pack(fill=tk.X, pady=2)
                tk.Label(row, text=f"{name}:", bg=Theme.BG_WHITE, fg=Theme.TEXT_MUTED,
                         font=('Segoe UI', 9), width=10, anchor=tk.W).pack(side=tk.LEFT)
                tk.Label(row, text=formula, bg=Theme.BG_WHITE, fg=color,
                         font=('Consolas', 10, 'bold')).pack(side=tk.LEFT)

            # 提示
            tk.Label(f, text=tip, bg=bg_color, fg=Theme.TEXT_SECONDARY,
                     font=('Segoe UI', 9), wraplength=350, justify=tk.LEFT).pack(fill=tk.X, pady=(8, 0))

    def create_right_panel(self):
        # 顶部工具栏 - 彩色标签
        tb = tk.Frame(self.right_frame, bg=Theme.BG_WHITE, height=55)
        tb.pack(fill=tk.X, pady=(0, 8))
        tb.pack_propagate(False)

        # 内边距
        tb_inner = tk.Frame(tb, bg=Theme.BG_WHITE)
        tb_inner.pack(fill=tk.BOTH, expand=True, padx=10, pady=8)

        self.chart_btns = {}
        charts = [('displacement', '📊 位移'), ('velocity', '📈 速度'), ('acceleration', '⚡ 加速度'),
                  ('pressure_angle', '📐 压力角'), ('force', '💪 力分析')]

        for key, text in charts:
            color = Theme.CHART_COLORS[key]
            bg = Theme.CHART_BG[key]

            btn = tk.Label(tb_inner, text=text, bg=bg, fg=color,
                           font=('Segoe UI', 10, 'bold'), padx=15, pady=6, cursor='hand2')
            btn.pack(side=tk.LEFT, padx=3)
            btn.bind('<Button-1>', lambda e, k=key: self.on_chart_select(k))
            self.chart_btns[key] = (btn, color, bg)

        self.update_chart_btns()

        # Cursor toggle - 右侧
        cf = tk.Frame(tb_inner, bg=Theme.BG_WHITE)
        cf.pack(side=tk.RIGHT)

        tk.Label(cf, text="🎯 Cursor:", bg=Theme.BG_WHITE, fg=Theme.TEXT_MUTED, font=('Segoe UI', 9)).pack(side=tk.LEFT)
        self.cursor_btn = tk.Label(cf, text=" ON ", bg=Theme.GREEN, fg="white",
                                   font=('Segoe UI', 9, 'bold'), padx=8, pady=2, cursor='hand2')
        self.cursor_btn.pack(side=tk.LEFT, padx=5)
        self.cursor_btn.bind('<Button-1>', self.toggle_cursor)

        ColorButton(tb_inner, "⚙ 坐标轴", self.show_axis_settings, Theme.TEXT_MUTED, width=90, height=32).pack(
            side=tk.RIGHT, padx=10)

        # Chart area with border
        cf = tk.Frame(self.right_frame, bg=Theme.BORDER, padx=1, pady=1)
        cf.pack(fill=tk.BOTH, expand=True)

        chart_inner = tk.Frame(cf, bg=Theme.BG_WHITE)
        chart_inner.pack(fill=tk.BOTH, expand=True)

        self.fig = Figure(figsize=(12, 9), dpi=100, facecolor='white')
        gs = self.fig.add_gridspec(2, 2, height_ratios=[1.2, 1], hspace=0.35, wspace=0.28)
        self.ax_main = self.fig.add_subplot(gs[0, :])
        self.ax_force = self.fig.add_subplot(gs[1, 0])
        self.ax_profile = self.fig.add_subplot(gs[1, 1])

        self.canvas = FigureCanvasTkAgg(self.fig, master=chart_inner)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        self.canvas.mpl_connect('motion_notify_event', self.on_mouse_move)

        # Stats bar - 彩色卡片
        sf = tk.Frame(self.right_frame, bg=Theme.BG_LIGHT, height=75)
        sf.pack(fill=tk.X, pady=(8, 0))
        sf.pack_propagate(False)

        self.stats = {}
        stats_config = [
            ('max_pa', '📐 最大压力角', '°', Theme.ORANGE, Theme.ORANGE_LIGHT),
            ('max_fr', '💪 最大径向力', 'N', Theme.PURPLE, Theme.PURPLE_LIGHT),
            ('max_ft', '⚡ 最大合力', 'N', Theme.RED, Theme.RED_LIGHT),
            ('max_v', '📈 最大速度', 'mm/rad', Theme.GREEN, Theme.GREEN_LIGHT)
        ]

        for key, label, unit, color, bg in stats_config:
            card = tk.Frame(sf, bg=bg, padx=15, pady=8)
            card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=4, pady=4)

            tk.Label(card, text=label, bg=bg, fg=Theme.TEXT_SECONDARY, font=('Segoe UI', 9)).pack(anchor=tk.W)

            vf = tk.Frame(card, bg=bg)
            vf.pack(anchor=tk.W)
            vl = tk.Label(vf, text="--", bg=bg, fg=color, font=('Consolas', 16, 'bold'))
            vl.pack(side=tk.LEFT)
            tk.Label(vf, text=f" {unit}", bg=bg, fg=Theme.TEXT_MUTED, font=('Segoe UI', 9)).pack(side=tk.LEFT)
            self.stats[key] = vl

    def on_chart_select(self, key):
        self.current_chart.set(key)
        self.update_chart_btns()
        self.update_plot()

    def update_chart_btns(self):
        cur = self.current_chart.get()
        for k, (btn, clr, bg) in self.chart_btns.items():
            if k == cur:
                btn.configure(bg=clr, fg="white")
            else:
                btn.configure(bg=bg, fg=clr)

    def toggle_cursor(self, e=None):
        self.cursor_enabled.set(not self.cursor_enabled.get())
        if self.cursor_enabled.get():
            self.cursor_btn.configure(text=" ON ", bg=Theme.GREEN, fg="white")
        else:
            self.cursor_btn.configure(text=" OFF ", bg=Theme.BG_GRAY, fg=Theme.TEXT_MUTED)
            self.clear_cursor()
            self.canvas.draw()

    def on_curve_change(self):
        if self.curve_type.get() == 'modifiedSine':
            self.mod_frame.pack(fill=tk.X, pady=(8, 0))
        else:
            self.mod_frame.pack_forget()
        self.calculate_and_plot()

    def on_follower_change(self):
        if self.follower_type.get() == 'cone':
            self.cone_widget.pack(fill=tk.X, pady=(8, 0))
        else:
            self.cone_widget.pack_forget()
        self.calculate_and_plot()

    def calculate_data(self):
        h, beta = self.lift.get(), np.radians(self.rotation_angle.get())
        base_r, draft = self.base_radius.get(), self.draft_angle.get()
        Fn, mu = self.normal_force.get(), self.friction_coef.get()
        n = self.resolution.get()

        angles = np.linspace(0, self.rotation_angle.get(), n + 1)
        data = {k: np.zeros(len(angles)) for k in ['angle', 'displacement', 'velocity', 'acceleration',
                                                   'pressure_angle', 'radial_force', 'tangential_force',
                                                   'friction_force', 'total_force', 'profile_x', 'profile_y']}
        data['angle'] = angles

        for i, ang in enumerate(np.radians(angles)):
            if self.curve_type.get() == 'sine':
                s, v, a = CamCurveCalculator.sine(ang, h, beta)
            elif self.curve_type.get() == 'constant':
                s, v, a = CamCurveCalculator.constant(ang, h, beta)
            else:
                s, v, a = CamCurveCalculator.modified_sine(ang, h, beta, self.mod_b1.get(), self.mod_b2.get())

            pa = calc_pressure_angle(v, base_r, s, draft, self.cam_type.get())
            Fr, Ft, Ff, Ftot = calc_forces(Fn, pa, mu, self.follower_type.get(), self.cone_angle.get())
            r = base_r if self.cam_type.get() == 'face' else base_r + s

            data['displacement'][i] = s
            data['velocity'][i] = v
            data['acceleration'][i] = a
            data['pressure_angle'][i] = pa
            data['radial_force'][i] = Fr
            data['tangential_force'][i] = Ft
            data['friction_force'][i] = Ff
            data['total_force'][i] = Ftot
            data['profile_x'][i] = r * np.cos(ang)
            data['profile_y'][i] = r * np.sin(ang)

        return data

    def calculate_and_plot(self):
        try:
            self.curve_data = self.calculate_data()
            self.update_plot()
            self.update_stats()
        except Exception as e:
            print(f"Error: {e}")

    def update_plot(self):
        if not self.curve_data: return
        d = self.curve_data

        for ax in [self.ax_main, self.ax_force, self.ax_profile]:
            ax.clear()
            ax.set_facecolor('white')
            ax.tick_params(colors=Theme.TEXT_MUTED, labelsize=9)
            ax.grid(True, alpha=0.3, color=Theme.BORDER, linestyle='--')
            for sp in ax.spines.values():
                sp.set_color(Theme.BORDER)

        cur = self.current_chart.get()
        clr = Theme.CHART_COLORS.get(cur, Theme.BLUE)

        titles = {'displacement': '📊 位移曲线 (Displacement)', 'velocity': '📈 速度曲线 (Velocity)',
                  'acceleration': '⚡ 加速度曲线 (Acceleration)', 'pressure_angle': '📐 压力角曲线 (Pressure Angle)',
                  'force': '💪 力分析曲线 (Force Analysis)'}
        units = {'displacement': 'mm', 'velocity': 'mm/rad', 'acceleration': 'mm/rad²', 'pressure_angle': '°',
                 'force': 'N'}

        if cur == 'force':
            self.ax_main.plot(d['angle'], d['radial_force'], color=Theme.PURPLE, lw=2.5, label='径向力', marker='',
                              markersize=0)
            self.ax_main.plot(d['angle'], d['tangential_force'], color=Theme.GREEN, lw=2.5, label='切向力')
            self.ax_main.plot(d['angle'], d['friction_force'], color=Theme.RED, lw=2.5, label='摩擦力')
            self.ax_main.plot(d['angle'], d['total_force'], color=Theme.ORANGE, lw=2.5, label='合力')
            self.ax_main.legend(loc='upper right', framealpha=0.95, edgecolor=Theme.BORDER)
        else:
            self.ax_main.plot(d['angle'], d[cur], color=clr, lw=2.5)
            self.ax_main.fill_between(d['angle'], 0, d[cur], color=clr, alpha=0.15)

        self.ax_main.set_xlabel('角度 (°)', color=Theme.TEXT_SECONDARY, fontsize=10)
        self.ax_main.set_ylabel(units[cur], color=Theme.TEXT_SECONDARY, fontsize=10)
        self.ax_main.set_title(titles[cur], color=Theme.TEXT_PRIMARY, fontsize=12, fontweight='bold', pad=10)
        self.ax_main.axhline(y=0, color=Theme.BORDER, lw=1)

        if not self.axis_auto[cur].get():
            self.ax_main.set_ylim(self.axis_min[cur].get(), self.axis_max[cur].get())

        # Force subplot
        self.ax_force.plot(d['angle'], d['radial_force'], color=Theme.PURPLE, lw=2, label='径向力')
        self.ax_force.plot(d['angle'], d['total_force'], color=Theme.ORANGE, lw=2, label='合力')
        self.ax_force.set_xlabel('角度 (°)', color=Theme.TEXT_SECONDARY, fontsize=9)
        self.ax_force.set_ylabel('力 (N)', color=Theme.TEXT_SECONDARY, fontsize=9)
        self.ax_force.set_title('💪 力分析', color=Theme.TEXT_PRIMARY, fontsize=10, fontweight='bold')
        self.ax_force.legend(loc='upper right', fontsize=8, framealpha=0.95)

        # Profile subplot
        if self.cam_type.get() == 'radial':
            self.ax_profile.plot(d['profile_x'], d['profile_y'], color=Theme.TEAL, lw=2.5)
            th = np.linspace(0, 2 * np.pi, 100)
            br = self.base_radius.get()
            self.ax_profile.plot(br * np.cos(th), br * np.sin(th), color=Theme.BORDER, ls='--', lw=1.5)
            self.ax_profile.set_aspect('equal')
            self.ax_profile.set_title('🔄 径向凸轮轮廓', color=Theme.TEXT_PRIMARY, fontsize=10, fontweight='bold')
        else:
            self.ax_profile.plot(d['angle'], d['displacement'], color=Theme.CYAN, lw=2.5)
            self.ax_profile.fill_between(d['angle'], 0, d['displacement'], alpha=0.2, color=Theme.CYAN)
            self.ax_profile.set_xlabel('角度 (°)', color=Theme.TEXT_SECONDARY, fontsize=9)
            self.ax_profile.set_ylabel('位移 (mm)', color=Theme.TEXT_SECONDARY, fontsize=9)
            self.ax_profile.set_title('📊 端面凸轮位移', color=Theme.TEXT_PRIMARY, fontsize=10, fontweight='bold')

        self.fig.tight_layout()
        self.canvas.draw()

    def on_mouse_move(self, event):
        if not self.cursor_enabled.get() or not self.curve_data: return
        if event.inaxes != self.ax_main:
            self.clear_cursor()
            self.canvas.draw_idle()
            return

        x = event.xdata
        if x is None: return

        angles = self.curve_data['angle']
        idx = np.argmin(np.abs(angles - x))
        if idx < 0 or idx >= len(angles): return

        self.clear_cursor()
        self.cursor_items.append(self.ax_main.axvline(x=angles[idx], color=Theme.TEXT_MUTED, ls='--', lw=1.5))

        cur = self.current_chart.get()
        if cur == 'force':
            curves = [('radial_force', '径向力', Theme.PURPLE), ('tangential_force', '切向力', Theme.GREEN),
                      ('friction_force', '摩擦力', Theme.RED), ('total_force', '合力', Theme.ORANGE)]
            for i, (k, n, c) in enumerate(curves):
                y = self.curve_data[k][idx]
                pt, = self.ax_main.plot(angles[idx], y, 'o', color=c, ms=10, mec='white', mew=2)
                self.cursor_items.append(pt)
                ann = self.ax_main.annotate(f'{n}: {y:.1f}N', xy=(angles[idx], y), xytext=(12, 8 + i * 18),
                                            textcoords='offset points', fontsize=9, color=c, fontweight='bold',
                                            bbox=dict(boxstyle='round,pad=0.4', fc='white', ec=c, alpha=0.95))
                self.cursor_items.append(ann)
        else:
            y = self.curve_data[cur][idx]
            clr = Theme.CHART_COLORS.get(cur, Theme.BLUE)
            pt, = self.ax_main.plot(angles[idx], y, 'o', color=clr, ms=12, mec='white', mew=2)
            self.cursor_items.append(pt)
            units = {'displacement': 'mm', 'velocity': 'mm/rad', 'acceleration': 'mm/rad²', 'pressure_angle': '°'}
            ann = self.ax_main.annotate(f'θ = {angles[idx]:.1f}°\n值 = {y:.4f} {units.get(cur, "")}',
                                        xy=(angles[idx], y), xytext=(15, 15), textcoords='offset points',
                                        fontsize=10, color=clr, fontweight='bold',
                                        bbox=dict(boxstyle='round,pad=0.5', fc='white', ec=clr, lw=2, alpha=0.95))
            self.cursor_items.append(ann)

        self.canvas.draw_idle()

    def clear_cursor(self):
        for item in self.cursor_items:
            try:
                item.remove()
            except:
                pass
        self.cursor_items = []

    def update_stats(self):
        if not self.curve_data: return
        d = self.curve_data
        self.stats['max_pa'].config(text=f"{np.max(d['pressure_angle']):.2f}")
        self.stats['max_fr'].config(text=f"{np.max(d['radial_force']):.2f}")
        self.stats['max_ft'].config(text=f"{np.max(d['total_force']):.2f}")
        self.stats['max_v'].config(text=f"{np.max(np.abs(d['velocity'])):.4f}")

    def show_axis_settings(self):
        dlg = tk.Toplevel(self.root)
        dlg.title("⚙ 坐标轴设置")
        dlg.geometry("480x380")
        dlg.configure(bg=Theme.BG_WHITE)
        dlg.transient(self.root)
        dlg.grab_set()

        # Title bar
        tb = tk.Frame(dlg, bg=Theme.BLUE, height=45)
        tb.pack(fill=tk.X)
        tk.Label(tb, text="⚙ 坐标轴范围设置", bg=Theme.BLUE, fg="white",
                 font=('Segoe UI', 12, 'bold')).pack(pady=10)

        mf = tk.Frame(dlg, bg=Theme.BG_WHITE, padx=25, pady=20)
        mf.pack(fill=tk.BOTH, expand=True)

        charts = [('displacement', '📊 位移', Theme.BLUE), ('velocity', '📈 速度', Theme.GREEN),
                  ('acceleration', '⚡ 加速度', Theme.RED), ('pressure_angle', '📐 压力角', Theme.ORANGE),
                  ('force', '💪 力分析', Theme.PURPLE)]

        for k, n, c in charts:
            row = tk.Frame(mf, bg=Theme.BG_WHITE)
            row.pack(fill=tk.X, pady=6)

            tk.Label(row, text=n, bg=Theme.BG_WHITE, fg=c, font=('Segoe UI', 10, 'bold'), width=12, anchor=tk.W).pack(
                side=tk.LEFT)

            cb = tk.Checkbutton(row, text="自动", bg=Theme.BG_WHITE, fg=Theme.TEXT_SECONDARY,
                                selectcolor=Theme.BG_LIGHT, variable=self.axis_auto[k], font=('Segoe UI', 9),
                                activebackground=Theme.BG_WHITE)
            cb.pack(side=tk.LEFT, padx=10)

            tk.Label(row, text="Min:", bg=Theme.BG_WHITE, fg=Theme.TEXT_MUTED, font=('Segoe UI', 9)).pack(side=tk.LEFT,
                                                                                                          padx=(10, 5))
            ef1 = tk.Frame(row, bg=c, padx=1, pady=1)
            ef1.pack(side=tk.LEFT)
            tk.Entry(ef1, textvariable=self.axis_min[k], width=8, bg=Theme.BG_WHITE, fg=c,
                     insertbackground=c, relief=tk.FLAT, font=('Consolas', 10)).pack()

            tk.Label(row, text="Max:", bg=Theme.BG_WHITE, fg=Theme.TEXT_MUTED, font=('Segoe UI', 9)).pack(side=tk.LEFT,
                                                                                                          padx=(15, 5))
            ef2 = tk.Frame(row, bg=c, padx=1, pady=1)
            ef2.pack(side=tk.LEFT)
            tk.Entry(ef2, textvariable=self.axis_max[k], width=8, bg=Theme.BG_WHITE, fg=c,
                     insertbackground=c, relief=tk.FLAT, font=('Consolas', 10)).pack()

        bf = tk.Frame(mf, bg=Theme.BG_WHITE)
        bf.pack(pady=25)
        ColorButton(bf, "✓ 应用", lambda: [self.update_plot(), dlg.destroy()], Theme.BLUE, width=100).pack(side=tk.LEFT,
                                                                                                           padx=10)
        ColorButton(bf, "✕ 取消", dlg.destroy, Theme.TEXT_MUTED, width=100).pack(side=tk.LEFT)

    def export_data(self, fmt):
        if not self.curve_data:
            messagebox.showwarning("⚠ 警告", "没有数据可导出")
            return

        ext = ".csv" if fmt == 'csv' else ".xlsx"
        ft = [("CSV", "*.csv")] if fmt == 'csv' else [("Excel", "*.xlsx")]
        fn = filedialog.asksaveasfilename(defaultextension=ext, filetypes=ft + [("All", "*.*")],
                                          initialfile=f"cam_{datetime.now().strftime('%Y%m%d_%H%M%S')}{ext}")
        if not fn: return

        try:
            d = self.curve_data
            curve_names = {"sine": "正弦", "constant": "等速", "modifiedSine": "修正正弦"}

            with open(fn, 'w', newline='', encoding='utf-8-sig') as f:
                w = csv.writer(f)
                w.writerow(['=== 凸轮曲线数据 ==='])
                w.writerow([f'生成时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}'])
                w.writerow([])
                w.writerow([f'凸轮类型: {"端面凸轮" if self.cam_type.get() == "face" else "径向凸轮"}'])
                w.writerow([f'运动规律: {curve_names.get(self.curve_type.get(), "未知")}'])
                w.writerow([
                               f'升程: {self.lift.get()}mm, 旋转角度: {self.rotation_angle.get()}°, 基圆半径: {self.base_radius.get()}mm'])
                if self.curve_type.get() == 'modifiedSine':
                    w.writerow([f'修正正弦参数: β₁={self.mod_b1.get()}, β₂={self.mod_b2.get()}'])
                w.writerow([])
                w.writerow(
                    ['角度(°)', '位移(mm)', '速度(mm/rad)', '加速度(mm/rad²)', '压力角(°)', '径向力(N)', '切向力(N)',
                     '摩擦力(N)', '合力(N)'])
                for i in range(len(d['angle'])):
                    w.writerow([f"{d['angle'][i]:.2f}", f"{d['displacement'][i]:.4f}", f"{d['velocity'][i]:.6f}",
                                f"{d['acceleration'][i]:.6f}", f"{d['pressure_angle'][i]:.2f}",
                                f"{d['radial_force'][i]:.2f}", f"{d['tangential_force'][i]:.2f}",
                                f"{d['friction_force'][i]:.2f}", f"{d['total_force'][i]:.2f}"])
            messagebox.showinfo("✅ 成功", f"数据已导出到:\n{fn}")
        except Exception as e:
            messagebox.showerror("❌ 错误", str(e))

    def get_params(self):
        return {k: getattr(self, k).get() for k in ['cam_type', 'curve_type', 'follower_type', 'lift', 'rotation_angle',
                                                    'base_radius', 'draft_angle', 'normal_force', 'friction_coef',
                                                    'cone_angle', 'resolution', 'mod_b1', 'mod_b2']}

    def set_params(self, p):
        for k, v in p.items():
            if hasattr(self, k): getattr(self, k).set(v)
        self.on_curve_change()
        self.on_follower_change()

    def load_configs(self):
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r', encoding='utf-8') as f: return json.load(f)
        except:
            pass
        return []

    def save_configs_file(self):
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.saved_configs, f, ensure_ascii=False, indent=2)
        except:
            pass

    def update_config_listbox(self):
        self.config_listbox.delete(0, tk.END)
        for c in self.saved_configs:
            cam = "端面" if c.get('cam_type') == 'face' else "径向"
            curve = {"sine": "正弦", "constant": "等速", "modifiedSine": "修正正弦"}.get(c.get('curve_type', ''), '?')
            self.config_listbox.insert(tk.END, f"📁 {c['name']} ({cam}, {curve})")

    def save_config(self):
        name = self.config_name_var.get().strip()
        if not name: messagebox.showwarning("⚠ 警告", "请输入配置名称"); return
        self.saved_configs.append(
            {'name': name, 'time': datetime.now().strftime("%Y-%m-%d %H:%M"), **self.get_params()})
        self.save_configs_file()
        self.update_config_listbox()
        self.config_name_var.set("")
        messagebox.showinfo("✅ 成功", f"配置 '{name}' 已保存")

    def load_selected_config(self):
        sel = self.config_listbox.curselection()
        if not sel: messagebox.showwarning("⚠ 警告", "请选择一个配置"); return
        c = self.saved_configs[sel[0]]
        self.set_params(c)
        self.calculate_and_plot()
        messagebox.showinfo("✅ 成功", f"配置 '{c['name']}' 已加载")

    def delete_selected_config(self):
        sel = self.config_listbox.curselection()
        if not sel: messagebox.showwarning("⚠ 警告", "请选择一个配置"); return
        c = self.saved_configs[sel[0]]
        if messagebox.askyesno("确认删除", f"确定要删除配置 '{c['name']}' 吗?"):
            del self.saved_configs[sel[0]]
            self.save_configs_file()
            self.update_config_listbox()

    def export_configs(self):
        if not self.saved_configs: messagebox.showwarning("⚠ 警告", "没有配置可导出"); return
        fn = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON", "*.json")])
        if fn:
            with open(fn, 'w', encoding='utf-8') as f: json.dump(self.saved_configs, f, ensure_ascii=False, indent=2)
            messagebox.showinfo("✅ 成功", f"配置已导出到:\n{fn}")

    def import_configs(self):
        fn = filedialog.askopenfilename(filetypes=[("JSON", "*.json")])
        if fn:
            try:
                with open(fn, 'r', encoding='utf-8') as f:
                    imp = json.load(f)
                if isinstance(imp, list):
                    self.saved_configs.extend(imp)
                    self.save_configs_file()
                    self.update_config_listbox()
                    messagebox.showinfo("✅ 成功", f"成功导入 {len(imp)} 个配置")
            except Exception as e:
                messagebox.showerror("❌ 错误", str(e))


def main():
    root = tk.Tk()
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except:
        pass
    app = CamCurveGenerator(root)
    root.mainloop()


if __name__ == "__main__":
    main()