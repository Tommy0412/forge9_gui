#!/usr/bin/env python3
"""Forge9 GUI - tkinter front-end for forge9.exe (https://github.com/nineforge0/forge9)

Put this next to forge9.exe (or browse to it) and run:  python forge9_gui.py
No third-party deps, Python 3.8+.
"""
import json
import os
import queue
import shlex
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog, ttk
from tkinter.scrolledtext import ScrolledText

CFG = os.path.join(os.path.expanduser("~"), ".forge9_gui.json")
IS_WIN = os.name == "nt"
DEFAULT_EXE = "forge9.exe" if IS_WIN else "forge9"


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Forge9 GUI")
        self.geometry("1250x850")
        self.minsize(1050, 660)
        self.q = queue.Queue()
        self.proc = None

        self.v = {k: tk.StringVar() for k in (
            "exe", "data", "dict", "archive",
            "extract_out", "extract_sel", "hex_entry", "hex_limit",
            "repack_out", "diff_other",
            "replace_idx", "replace_file", "replace_out",
            "dec_entry", "dec_extra",
            "model_entries", "model_out", "model_lod", "model_ttpf",
            "model_ped_meta", "model_dedup", "model_dump_buffers", "model_bind",
            "tex_store", "tex_idx", "tex_out", "tex_slice",
            "bcpack_store", "bcpack_chunk", "bcpack_codec", "bcpack_out", "bcpack_widths",
            "cp_ref", "cp_capture", "cp_layout", "cp_stride", "cp_offset",
            "cp_count", "cp_slots", "cp_tolerance", "cp_clip_tolerance",
            "cp_ndc_limit", "cp_top",
            "ped_entry", "ped_part", "ped_normal",
            "wardrobe_entry",
            "og_entry", "og_tree",
            "audio_entry", "audio_out",
            "serve_port", "serve_textures", "serve_dedup",
            "mod_file", "mod_archive", "mod_out",
            "make_path", "make_orig", "make_edit",
            "hash_name", "stats_top", "tree_depth",
            "search_magic", "search_ext", "search_min", "search_grep", "search_grep_hex",
            "custom",
        )}
        self.b = {k: tk.BooleanVar() for k in (
            "list_rec", "list_json",
            "stats_json",
            "search_drawable",
            "repack_verify",
            "diff_json",
            "catalog_json",
            "schema_json",
            "mod_verify",
            "dec_summary", "dec_json", "dec_raw", "dec_mesh",
            "dec_structs", "dec_roots",
            "isa_summary", "isa_opcodes", "isa_rt_census", "isa_uniformity",
            "model_materials_json",
            "cp_meshlet_order",
            "ped_variations",
            "og_census", "og_json",
            "serve_open",
        )}
        self.dec_cmd = tk.StringVar(value="awc")

        self.v["exe"].set(self._find_exe())
        self.v["hex_limit"].set("512")
        self.v["stats_top"].set("10")
        self.v["tree_depth"].set("3")
        self.v["model_lod"].set("0")
        self.v["make_path"].set("0")
        self.v["tex_slice"].set("0")
        self.v["cp_layout"].set("clip")
        self.v["cp_tolerance"].set("0.001")
        self.v["cp_clip_tolerance"].set("0.001")
        self.v["cp_ndc_limit"].set("16")
        self.v["cp_top"].set("20")
        self.v["serve_port"].set("9090")

        self._load_cfg()
        self._build()
        self.protocol("WM_DELETE_WINDOW", self._close)
        self.after(50, self._pump)

    # ---------- config ----------
    def _find_exe(self):
        here = os.path.dirname(os.path.abspath(sys.argv[0]))
        for p in (os.path.join(here, DEFAULT_EXE), os.path.join(os.getcwd(), DEFAULT_EXE)):
            if os.path.isfile(p):
                return p
        return DEFAULT_EXE

    def _load_cfg(self):
        try:
            with open(CFG, encoding="utf-8") as f:
                for k, val in json.load(f).items():
                    if k in ("exe", "data", "dict", "archive") and val:
                        self.v[k].set(val)
        except Exception:
            pass

    def _close(self):
        try:
            with open(CFG, "w", encoding="utf-8") as f:
                json.dump({k: self.v[k].get() for k in ("exe", "data", "dict", "archive")}, f)
        except Exception:
            pass
        self.stop()
        self.destroy()

    # ---------- UI helpers ----------
    def row(self, parent, r, label, var, browse=None, width=50):
        ttk.Label(parent, text=label).grid(row=r, column=0, sticky="w", padx=4, pady=2)
        ttk.Entry(parent, textvariable=var, width=width).grid(row=r, column=1, sticky="we", padx=4, pady=2)
        if browse:
            ttk.Button(parent, text="...", width=3,
                       command=lambda: self.browse(var, browse)).grid(row=r, column=2, padx=2)
        parent.columnconfigure(1, weight=1)

    def browse(self, var, kind):
        if kind == "open":
            p = filedialog.askopenfilename()
        elif kind == "save":
            p = filedialog.asksaveasfilename()
        else:
            p = filedialog.askdirectory()
        if p:
            var.set(p)

    def _build(self):
        top = ttk.LabelFrame(self, text="Setup")
        top.pack(fill="x", padx=6, pady=4)
        self.row(top, 0, "forge9 exe", self.v["exe"], "open")
        self.row(top, 1, "Data dir (tables.bin + keys.bin)", self.v["data"], "dir")
        self.row(top, 2, "Name dictionary (optional)", self.v["dict"], "open")
        self.row(top, 3, "Archive (.rpf)", self.v["archive"], "open")
        ttk.Button(top, text="Test Data", command=self.test_data).grid(row=4, column=0, padx=4, pady=2, sticky="w")

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=6)
        self._tab_inspect(nb)
        self._tab_schema(nb)
        self._tab_extract(nb)
        self._tab_repack(nb)
        self._tab_decoders(nb)
        self._tab_shaders(nb)
        self._tab_model(nb)
        self._tab_texture(nb)
        self._tab_audio(nb)
        self._tab_bcpack(nb)
        self._tab_checkpos(nb)
        self._tab_pedmeta(nb)
        self._tab_wardrobe(nb)
        self._tab_objectgraph(nb)
        self._tab_serve(nb)
        self._tab_mods(nb)
        self._tab_misc(nb)

        bar = ttk.Frame(self)
        bar.pack(fill="x", padx=6, pady=(6, 0))
        self.status = ttk.Label(bar, text="Idle")
        self.status.pack(side="left")
        ttk.Button(bar, text="Clear", command=lambda: self.out.delete("1.0", "end")).pack(side="right")
        ttk.Button(bar, text="Save output", command=self.save_out).pack(side="right", padx=4)
        ttk.Button(bar, text="Stop", command=self.stop).pack(side="right")

        self.out = ScrolledText(self, font=("Consolas" if IS_WIN else "monospace", 10), wrap="none")
        self.out.pack(fill="both", expand=True, padx=6, pady=6)

    def _tab(self, nb, name):
        f = ttk.Frame(nb, padding=6)
        nb.add(f, text=name)
        return f

    # ---------- tabs ----------
    def _tab_inspect(self, nb):
        f = self._tab(nb, "Inspect")
        ttk.Button(f, text="Info", command=lambda: self.run_a("info")).grid(row=0, column=0, padx=4, pady=3, sticky="w")

        ttk.Button(f, text="List", command=self.do_list).grid(row=1, column=0, padx=4, pady=3, sticky="w")
        ttk.Checkbutton(f, text="--recursive", variable=self.b["list_rec"]).grid(row=1, column=1, sticky="w")
        ttk.Checkbutton(f, text="--json", variable=self.b["list_json"]).grid(row=1, column=2, sticky="w")

        ttk.Button(f, text="Stats", command=self.do_stats).grid(row=2, column=0, padx=4, pady=3, sticky="w")
        ttk.Entry(f, textvariable=self.v["stats_top"], width=6).grid(row=2, column=1, sticky="w")
        ttk.Label(f, text="top N").grid(row=2, column=1, sticky="e")
        ttk.Checkbutton(f, text="--json", variable=self.b["stats_json"]).grid(row=2, column=2, sticky="w")

        ttk.Button(f, text="Tree", command=self.do_tree).grid(row=3, column=0, padx=4, pady=3, sticky="w")
        ttk.Entry(f, textvariable=self.v["tree_depth"], width=6).grid(row=3, column=1, sticky="w")
        ttk.Label(f, text="depth").grid(row=3, column=1, sticky="e")

        ttk.Button(f, text="Search", command=self.do_search).grid(row=4, column=0, padx=4, pady=3, sticky="w")
        ttk.Entry(f, textvariable=self.v["search_magic"], width=8).grid(row=4, column=1, sticky="w")
        ttk.Label(f, text="magic").grid(row=4, column=1, sticky="e")
        ttk.Entry(f, textvariable=self.v["search_ext"], width=6).grid(row=4, column=2, sticky="w")
        ttk.Label(f, text="ext").grid(row=4, column=2, sticky="e")
        ttk.Entry(f, textvariable=self.v["search_min"], width=10).grid(row=4, column=3, sticky="w")
        ttk.Label(f, text="min-size").grid(row=4, column=3, sticky="e")
        ttk.Checkbutton(f, text="--drawable", variable=self.b["search_drawable"]).grid(row=4, column=4, sticky="w")

        ttk.Label(f, text="grep").grid(row=5, column=0, sticky="w", padx=4)
        ttk.Entry(f, textvariable=self.v["search_grep"], width=20).grid(row=5, column=1, sticky="w", padx=4)
        ttk.Label(f, text="grep-hex").grid(row=5, column=2, sticky="w", padx=4)
        ttk.Entry(f, textvariable=self.v["search_grep_hex"], width=20).grid(row=5, column=3, columnspan=2, sticky="we", padx=4)

        ttk.Button(f, text="Harvest", command=self.do_harvest).grid(row=6, column=0, padx=4, pady=3, sticky="w")

        ttk.Button(f, text="Catalog", command=self.do_catalog).grid(row=7, column=0, padx=4, pady=3, sticky="w")
        ttk.Checkbutton(f, text="--json", variable=self.b["catalog_json"]).grid(row=7, column=1, sticky="w")
        ttk.Button(f, text="Write dict...", command=self.do_catalog_dict).grid(row=7, column=2, sticky="w")

    def _tab_schema(self, nb):
        f = self._tab(nb, "Schema DB")
        ttk.Label(f, text="Collect PSIN struct/enum definitions across archives").grid(row=0, column=0, columnspan=3, sticky="w", padx=4, pady=4)
        ttk.Button(f, text="Schema DB (current archive)", command=self.do_schema).grid(row=1, column=0, padx=4, pady=4, sticky="w")
        ttk.Checkbutton(f, text="--json", variable=self.b["schema_json"]).grid(row=1, column=1, sticky="w")

    def _tab_extract(self, nb):
        f = self._tab(nb, "Extract / Hexdump")
        self.row(f, 0, "Output dir", self.v["extract_out"], "dir")
        self.row(f, 1, "Entries (e.g. 0,1,5 - empty = all)", self.v["extract_sel"])
        ttk.Button(f, text="Extract", command=self.do_extract).grid(row=2, column=1, sticky="w", padx=4, pady=4)

        self.row(f, 3, "Hexdump entry (a/b for nested)", self.v["hex_entry"])
        self.row(f, 4, "Limit bytes", self.v["hex_limit"], width=10)
        ttk.Button(f, text="Hexdump", command=self.do_hex).grid(row=5, column=1, sticky="w", padx=4, pady=4)

    def _tab_repack(self, nb):
        f = self._tab(nb, "Repack / Replace / Diff")
        ttk.Label(f, text="Patches (entry=file), one per line:").grid(row=0, column=0, columnspan=3, sticky="w")
        self.patches = tk.Text(f, height=4, width=60)
        self.patches.grid(row=1, column=0, columnspan=3, sticky="we", padx=4)
        ttk.Button(f, text="Add patch...", command=self.add_patch).grid(row=1, column=3, padx=4, sticky="n")
        self.row(f, 2, "Output .rpf", self.v["repack_out"], "save")
        ttk.Checkbutton(f, text="--verify", variable=self.b["repack_verify"]).grid(row=3, column=1, sticky="w")
        ttk.Button(f, text="Repack", command=self.do_repack).grid(row=3, column=2, sticky="e")

        ttk.Separator(f).grid(row=4, column=0, columnspan=4, sticky="we", pady=8)

        ttk.Label(f, text="Replace (in-place, same size):").grid(row=5, column=0, columnspan=4, sticky="w")
        self.row(f, 6, "Entry index", self.v["replace_idx"], width=10)
        self.row(f, 7, "Replacement file", self.v["replace_file"], "open")
        self.row(f, 8, "Output .rpf", self.v["replace_out"], "save")
        ttk.Button(f, text="Replace", command=self.do_replace).grid(row=9, column=1, sticky="w", padx=4, pady=4)

        ttk.Separator(f).grid(row=10, column=0, columnspan=4, sticky="we", pady=8)

        self.row(f, 11, "Diff vs. other archive", self.v["diff_other"], "open")
        ttk.Checkbutton(f, text="--json", variable=self.b["diff_json"]).grid(row=12, column=1, sticky="w")
        ttk.Button(f, text="Diff", command=self.do_diff).grid(row=12, column=2, sticky="e")

    def _tab_decoders(self, nb):
        f = self._tab(nb, "Decoders")
        ttk.Label(f, text="Command").grid(row=0, column=0, sticky="w", padx=4)
        ttk.Combobox(f, textvariable=self.dec_cmd, state="readonly", width=14,
                     values=["awc", "bink", "resource"]).grid(row=0, column=1, sticky="w", padx=4, pady=2)
        self.row(f, 1, "Entry (e.g. 12 or 5/3)", self.v["dec_entry"])
        self.row(f, 2, "Extra args", self.v["dec_extra"])
        ttk.Button(f, text="Run", command=self.do_decode).grid(row=3, column=1, sticky="w", padx=4, pady=4)

    def _tab_shaders(self, nb):
        f = self._tab(nb, "Shaders")
        ttk.Label(f, text="Entry (SGD5 or PS09)").grid(row=0, column=0, sticky="w", padx=4)
        ttk.Entry(f, textvariable=self.v["dec_entry"], width=20).grid(row=0, column=1, sticky="w", padx=4)

        ttk.Button(f, text="Shaders list", command=lambda: self.do_shader("shaders")).grid(row=1, column=0, padx=4, pady=3, sticky="w")
        ttk.Checkbutton(f, text="--summary", variable=self.b["dec_summary"]).grid(row=1, column=1, sticky="w")

        ttk.Button(f, text="FSSM", command=lambda: self.do_shader("fssm")).grid(row=2, column=0, padx=4, pady=3, sticky="w")
        ttk.Checkbutton(f, text="--roots", variable=self.b["dec_roots"]).grid(row=2, column=1, sticky="w")
        ttk.Checkbutton(f, text="--json", variable=self.b["dec_json"]).grid(row=2, column=2, sticky="w")

        ttk.Button(f, text="ISA", command=lambda: self.do_shader("isa")).grid(row=3, column=0, padx=4, pady=3, sticky="w")
        ttk.Checkbutton(f, text="--summary", variable=self.b["isa_summary"]).grid(row=3, column=1, sticky="w")
        ttk.Checkbutton(f, text="--opcodes", variable=self.b["isa_opcodes"]).grid(row=3, column=2, sticky="w")
        ttk.Checkbutton(f, text="--rt-census", variable=self.b["isa_rt_census"]).grid(row=3, column=3, sticky="w")
        ttk.Checkbutton(f, text="--uniformity", variable=self.b["isa_uniformity"]).grid(row=3, column=4, sticky="w")

        ttk.Button(f, text="Disasm", command=lambda: self.do_shader("disasm")).grid(row=4, column=0, padx=4, pady=3, sticky="w")
        ttk.Checkbutton(f, text="--raw", variable=self.b["dec_raw"]).grid(row=4, column=1, sticky="w")
        ttk.Label(f, text="--shader").grid(row=4, column=2, sticky="e")
        ttk.Entry(f, textvariable=self.v["dec_extra"], width=10).grid(row=4, column=3, sticky="w")

        ttk.Button(f, text="Pipelines", command=lambda: self.do_shader("pipelines")).grid(row=5, column=0, padx=4, pady=3, sticky="w")
        ttk.Checkbutton(f, text="--mesh", variable=self.b["dec_mesh"]).grid(row=5, column=1, sticky="w")

    def _tab_model(self, nb):
        f = self._tab(nb, "Model")
        self.row(f, 0, "Model entries (space sep.)", self.v["model_entries"])
        self.row(f, 1, "Output (.glb/.gltf/.obj)", self.v["model_out"], "save")
        self.row(f, 2, "LOD", self.v["model_lod"], width=6)
        self.row(f, 3, ".ttpf store (optional)", self.v["model_ttpf"], "open")
        self.row(f, 4, "Ped-meta PSIN entry (optional)", self.v["model_ped_meta"], width=10)
        self.row(f, 5, "Dedup archive (optional)", self.v["model_dedup"], "open")
        self.row(f, 6, "Dump buffers dir (optional)", self.v["model_dump_buffers"], "dir")
        self.row(f, 7, "Bind (e.g. diffuse=HEXKEY)", self.v["model_bind"])
        ttk.Checkbutton(f, text="--materials-json", variable=self.b["model_materials_json"]).grid(row=8, column=1, sticky="w")
        ttk.Button(f, text="Export model", command=self.do_model).grid(row=9, column=1, sticky="w", padx=4, pady=4)

    def _tab_texture(self, nb):
        f = self._tab(nb, "Texture")
        self.row(f, 0, "Texture store (.ttpf)", self.v["tex_store"], "open")
        self.row(f, 1, "Texture index", self.v["tex_idx"], width=8)
        self.row(f, 2, "Output file (.dds / .png)", self.v["tex_out"], "save")
        self.row(f, 3, "Array slice (0 = first)", self.v["tex_slice"], width=6)
        r = ttk.Frame(f)
        r.grid(row=4, column=1, sticky="w", pady=4)
        ttk.Button(r, text="List", command=lambda: self.do_tex("list")).pack(side="left", padx=2)
        ttk.Button(r, text="Budget", command=lambda: self.do_tex("budget")).pack(side="left", padx=2)
        ttk.Button(r, text="Extract DDS", command=lambda: self.do_tex("extract")).pack(side="left", padx=2)
        ttk.Button(r, text="Decode PNG", command=lambda: self.do_tex("decode")).pack(side="left", padx=2)

    def _tab_audio(self, nb):
        f = self._tab(nb, "Audio")
        self.row(f, 0, "Entry (AWC, e.g. 12 or 5/3)", self.v["audio_entry"])
        ttk.Button(f, text="List streams", command=self.do_audio_list).grid(row=1, column=1, sticky="w", padx=4, pady=4)
        ttk.Separator(f).grid(row=2, column=0, columnspan=3, sticky="we", pady=8)
        ttk.Label(f, text="Export audio streams as .opus:").grid(row=3, column=0, columnspan=3, sticky="w", padx=4)
        self.row(f, 4, "Output directory", self.v["audio_out"], "dir")
        ttk.Button(f, text="Export .opus", command=self.do_audio_export).grid(row=5, column=1, sticky="w", padx=4, pady=4)

    def _tab_bcpack(self, nb):
        f = self._tab(nb, "BCPack")
        self.row(f, 0, "BCPack store", self.v["bcpack_store"], "open")
        self.row(f, 1, "Chunk index (empty = all via --codec)", self.v["bcpack_chunk"], width=10)
        self.row(f, 2, "Codec (bc3/bc5/bc6h/bc7)", self.v["bcpack_codec"], width=10)
        self.row(f, 3, "Output file (optional)", self.v["bcpack_out"], "save")
        self.row(f, 4, "Widths override (e.g. 4,4,8,8,...)", self.v["bcpack_widths"])
        ttk.Button(f, text="Analyze", command=self.do_bcpack).grid(row=5, column=1, sticky="w", padx=4, pady=4)

    def _tab_checkpos(self, nb):
        f = self._tab(nb, "Check Positions")
        self.row(f, 0, "Reference JSON (g<i>.json)", self.v["cp_ref"], "open")
        self.row(f, 1, "Capture (raw bytes)", self.v["cp_capture"], "open")
        self.row(f, 2, "Layout (stored/float3/clip)", self.v["cp_layout"], width=10)
        self.row(f, 3, "Stride", self.v["cp_stride"], width=10)
        self.row(f, 4, "Offset", self.v["cp_offset"], width=10)
        self.row(f, 5, "Count", self.v["cp_count"], width=10)
        self.row(f, 6, "Meshlet slots", self.v["cp_slots"], width=10)
        self.row(f, 7, "Tolerance", self.v["cp_tolerance"], width=10)
        self.row(f, 8, "Clip tolerance", self.v["cp_clip_tolerance"], width=10)
        self.row(f, 9, "NDC limit", self.v["cp_ndc_limit"], width=10)
        self.row(f, 10, "Top offenders", self.v["cp_top"], width=10)
        ttk.Checkbutton(f, text="--meshlet-order", variable=self.b["cp_meshlet_order"]).grid(row=11, column=1, sticky="w")
        ttk.Button(f, text="Check", command=self.do_checkpos).grid(row=12, column=1, sticky="w", padx=4, pady=4)

    def _tab_pedmeta(self, nb):
        f = self._tab(nb, "Ped Meta")
        self.row(f, 0, "Entry (a/b for nested)", self.v["ped_entry"])
        ttk.Button(f, text="Part table", command=self.do_pedmeta).grid(row=1, column=1, sticky="w", padx=4, pady=4)
        ttk.Checkbutton(f, text="--variations", variable=self.b["ped_variations"]).grid(row=1, column=2, sticky="w")
        self.row(f, 2, "Part id (hex, only variations)", self.v["ped_part"], width=10)
        self.row(f, 3, "Normal key (hex, only variations)", self.v["ped_normal"], width=20)

    def _tab_wardrobe(self, nb):
        f = self._tab(nb, "Wardrobe")
        ttk.Label(f, text="Wardrobe catalog: texture bindings per drawable part").grid(row=0, column=0, columnspan=3, sticky="w", padx=4, pady=4)
        self.row(f, 1, "Entry (wardrobe PSIN resource)", self.v["wardrobe_entry"])
        ttk.Button(f, text="List wardrobe", command=self.do_wardrobe).grid(row=2, column=1, sticky="w", padx=4, pady=4)

    def _tab_objectgraph(self, nb):
        f = self._tab(nb, "Object Graph")
        self.row(f, 0, "Entry (a/b for nested)", self.v["og_entry"])
        self.row(f, 1, "Root tree (hex, optional)", self.v["og_tree"], width=20)
        ttk.Checkbutton(f, text="--census", variable=self.b["og_census"]).grid(row=2, column=1, sticky="w")
        ttk.Checkbutton(f, text="--json", variable=self.b["og_json"]).grid(row=2, column=2, sticky="w")
        ttk.Button(f, text="Parse", command=self.do_objectgraph).grid(row=3, column=1, sticky="w", padx=4, pady=4)

    def _tab_serve(self, nb):
        f = self._tab(nb, "Web Viewer")
        ttk.Label(f, text="Launch local web viewer for archive contents, 3D models, textures, audio").grid(row=0, column=0, columnspan=3, sticky="w", padx=4, pady=4)
        self.row(f, 1, "HTTP port", self.v["serve_port"], width=10)
        self.row(f, 2, "Texture stores (optional)", self.v["serve_textures"], "open")
        self.row(f, 3, "Dedup archive (optional)", self.v["serve_dedup"], "open")
        ttk.Checkbutton(f, text="--open (open browser automatically)", variable=self.b["serve_open"]).grid(row=4, column=1, sticky="w")
        ttk.Button(f, text="Launch server", command=self.do_serve).grid(row=5, column=1, sticky="w", padx=4, pady=4)
        ttk.Label(f, text="Server runs until you press Stop.", foreground="gray").grid(row=6, column=0, columnspan=3, sticky="w", padx=4)

    def _tab_mods(self, nb):
        f = self._tab(nb, "Mod packs")
        self.row(f, 0, "mod.toml", self.v["mod_file"], "open")
        self.row(f, 1, "Archive override (optional)", self.v["mod_archive"], "open")
        self.row(f, 2, "Output .rpf (apply)", self.v["mod_out"], "save")
        ttk.Checkbutton(f, text="--verify after apply", variable=self.b["mod_verify"]).grid(row=3, column=1, sticky="w")
        r = ttk.Frame(f)
        r.grid(row=4, column=1, sticky="w", pady=4)
        ttk.Button(r, text="Init template", command=lambda: self.run(["mod", "init"])).pack(side="left", padx=2)
        ttk.Button(r, text="Verify", command=lambda: self.do_mod("verify")).pack(side="left", padx=2)
        ttk.Button(r, text="Apply", command=lambda: self.do_mod("apply")).pack(side="left", padx=2)
        ttk.Separator(f).grid(row=5, column=0, columnspan=3, sticky="we", pady=6)
        self.row(f, 6, "make: entry path", self.v["make_path"], width=10)
        self.row(f, 7, "make: original file", self.v["make_orig"], "open")
        self.row(f, 8, "make: edited file", self.v["make_edit"], "open")
        ttk.Button(f, text="Mod make (print TOML)", command=self.do_make).grid(row=9, column=1, sticky="w", padx=4, pady=4)

    def _tab_misc(self, nb):
        f = self._tab(nb, "Misc")
        self.row(f, 0, "joaat hash of name", self.v["hash_name"])
        ttk.Button(f, text="Hash", command=lambda: self.run(["hash", self.v["hash_name"].get()])).grid(row=1, column=1, sticky="w", padx=4)
        self.row(f, 2, "Custom args (after global flags)", self.v["custom"])
        ttk.Button(f, text="Run custom", command=lambda: self.run(shlex.split(self.v["custom"].get(), posix=not IS_WIN))).grid(row=3, column=1, sticky="w", padx=4, pady=4)
        ttk.Button(f, text="forge9 --help", command=lambda: self.run(["--help"])).grid(row=4, column=1, sticky="w", padx=4)

    # ---------- actions ----------
    def arc(self):
        a = self.v["archive"].get().strip()
        if not a:
            messagebox.showwarning("Forge9", "Pick an archive first.")
            return None
        return a

    def run_a(self, *args):
        a = self.arc()
        if a:
            self.run([args[0], a, *args[1:]])

    def do_list(self):
        x = []
        if self.b["list_rec"].get(): x.append("--recursive")
        if self.b["list_json"].get(): x.append("--json")
        self.run_a("list", *x)

    def do_stats(self):
        x = ["--top", self.v["stats_top"].get() or "10"]
        if self.b["stats_json"].get(): x.append("--json")
        self.run_a("stats", *x)

    def do_tree(self):
        self.run_a("tree", "--depth", self.v["tree_depth"].get() or "3")

    def do_search(self):
        x = []
        if self.v["search_magic"].get(): x += ["--magic", self.v["search_magic"].get()]
        if self.v["search_ext"].get(): x += ["--ext", self.v["search_ext"].get()]
        if self.v["search_min"].get(): x += ["--min-size", self.v["search_min"].get()]
        if self.v["search_grep"].get(): x += ["--grep", self.v["search_grep"].get()]
        if self.v["search_grep_hex"].get(): x += ["--grep-hex", self.v["search_grep_hex"].get()]
        if self.b["search_drawable"].get(): x.append("--drawable")
        self.run_a("search", *x)

    def do_harvest(self):
        a = self.arc()
        if a:
            self.run(["harvest", a])

    def do_catalog(self):
        a = self.arc()
        if a:
            self.run(["catalog", a] + (["--json"] if self.b["catalog_json"].get() else []))

    def do_catalog_dict(self):
        a = self.arc()
        if not a: return
        p = filedialog.asksaveasfilename(defaultextension=".txt", title="Write dictionary")
        if p:
            self.run(["catalog", a, "--write-dict", p])

    def do_schema(self):
        a = self.arc()
        if a:
            self.run(["schema-db", a] + (["--json"] if self.b["schema_json"].get() else []))

    def do_extract(self):
        a = self.arc()
        if not a: return
        cmd = ["extract", a]
        if self.v["extract_sel"].get().strip(): cmd += ["--select", self.v["extract_sel"].get().strip()]
        if self.v["extract_out"].get().strip(): cmd += ["-o", self.v["extract_out"].get().strip()]
        self.run(cmd)

    def do_hex(self):
        a = self.arc()
        if a and self.v["hex_entry"].get().strip():
            self.run(["hexdump", a, self.v["hex_entry"].get().strip(),
                      "--limit", self.v["hex_limit"].get() or "512"])

    def add_patch(self):
        e = simpledialog.askstring("Entry", "Entry index (e.g. 6 or 5/3):")
        if not e: return
        p = filedialog.askopenfilename(title="Replacement file")
        if p: self.patches.insert("end", f"{e}={p}\n")

    def do_repack(self):
        a = self.arc()
        out = self.v["repack_out"].get().strip()
        pl = [l.strip() for l in self.patches.get("1.0", "end").splitlines() if l.strip()]
        if not a or not out or not pl:
            messagebox.showwarning("Forge9", "Need archive, output path and at least one patch.")
            return
        cmd = ["repack", a]
        for p in pl: cmd += ["--patch", p]
        cmd += ["-o", out]
        if self.b["repack_verify"].get(): cmd.append("--verify")
        self.run(cmd)

    def do_replace(self):
        a = self.arc()
        if not a: return
        idx = self.v["replace_idx"].get().strip()
        f = self.v["replace_file"].get().strip()
        o = self.v["replace_out"].get().strip() or "out.rpf"
        if not idx or not f:
            messagebox.showwarning("Forge9", "Need entry index and replacement file.")
            return
        self.run(["replace", a, idx, "--file", f, "-o", o])

    def do_diff(self):
        a = self.arc()
        o = self.v["diff_other"].get().strip()
        if a and o:
            self.run(["diff", a, o] + (["--json"] if self.b["diff_json"].get() else []))

    def do_decode(self):
        a = self.arc()
        e = self.v["dec_entry"].get().strip()
        if not a or not e: return
        extra = shlex.split(self.v["dec_extra"].get(), posix=not IS_WIN)
        self.run([self.dec_cmd.get(), a, e] + extra)

    def do_shader(self, cmd):
        a = self.arc()
        e = self.v["dec_entry"].get().strip()
        if not a or not e: return
        args = [cmd, a, e]
        if cmd == "shaders" and self.b["dec_summary"].get(): args.append("--summary")
        if cmd == "fssm":
            if self.b["dec_roots"].get(): args.append("--roots")
            if self.b["dec_json"].get(): args.append("--json")
            if self.v["dec_extra"].get().strip(): args += ["--shader", self.v["dec_extra"].get().strip()]
        if cmd == "isa":
            if self.b["isa_summary"].get(): args.append("--summary")
            if self.b["isa_opcodes"].get(): args.append("--opcodes")
            if self.b["isa_rt_census"].get(): args.append("--rt-census")
            if self.b["isa_uniformity"].get(): args.append("--uniformity")
        if cmd == "disasm":
            if self.b["dec_raw"].get(): args.append("--raw")
            if self.v["dec_extra"].get().strip(): args += ["--shader", self.v["dec_extra"].get().strip()]
        if cmd == "pipelines" and self.b["dec_mesh"].get(): args.append("--mesh")
        self.run(args)

    def do_model(self):
        a = self.arc()
        ents = self.v["model_entries"].get().split()
        out = self.v["model_out"].get().strip()
        if not a or not ents or not out: return
        cmd = ["model", a, *ents]
        cmd += ["--obj", out] if out.lower().endswith(".obj") else ["-o", out]
        if self.v["model_lod"].get().strip() not in ("", "0"):
            cmd += ["--lod", self.v["model_lod"].get().strip()]
        if self.v["model_ttpf"].get().strip():
            cmd += ["--textures", self.v["model_ttpf"].get().strip()]
        if self.v["model_ped_meta"].get().strip():
            cmd += ["--ped-meta", self.v["model_ped_meta"].get().strip()]
        if self.v["model_dedup"].get().strip():
            cmd += ["--dedup", self.v["model_dedup"].get().strip()]
        if self.v["model_dump_buffers"].get().strip():
            cmd += ["--dump-buffers", self.v["model_dump_buffers"].get().strip()]
        if self.b["model_materials_json"].get():
            cmd.append("--materials-json")
        # NOVO: --bind (može više puta)
        bind = self.v["model_bind"].get().strip()
        if bind:
            for b in bind.split():
                cmd += ["--bind", b]
        self.run(cmd)

    def do_tex(self, mode):
        s = self.v["tex_store"].get().strip()
        i = self.v["tex_idx"].get().strip()
        o = self.v["tex_out"].get().strip()
        if not s: return
        cmd = ["texture", s]
        if mode == "budget":
            cmd.append("--budget")
        elif mode in ("extract", "decode"):
            if not i or not o:
                messagebox.showwarning("Forge9", "Need texture index and output file.")
                return
            cmd += [f"--{mode}", i, "-o", o]
            sl = self.v["tex_slice"].get().strip()
            if sl and sl != "0":
                cmd += ["--slice", sl]
        self.run(cmd)

    def do_audio_list(self):
        a = self.arc()
        e = self.v["audio_entry"].get().strip()
        if not a or not e: return
        self.run(["awc", a, e])

    def do_audio_export(self):
        a = self.arc()
        e = self.v["audio_entry"].get().strip()
        if not a or not e: return
        cmd = ["audio-export", a, e]
        if self.v["audio_out"].get().strip():
            cmd += ["-o", self.v["audio_out"].get().strip()]
        self.run(cmd)

    def do_bcpack(self):
        s = self.v["bcpack_store"].get().strip()
        if not s:
            messagebox.showwarning("Forge9", "Pick a BCPack store first.")
            return
        cmd = ["bcpack-analyze", s]
        chunk = self.v["bcpack_chunk"].get().strip()
        codec = self.v["bcpack_codec"].get().strip()
        if codec: cmd += ["--codec", codec]
        elif chunk: cmd.append(chunk)
        if self.v["bcpack_out"].get().strip(): cmd += ["-o", self.v["bcpack_out"].get().strip()]
        if self.v["bcpack_widths"].get().strip(): cmd += ["--widths", self.v["bcpack_widths"].get().strip()]
        self.run(cmd)

    def do_checkpos(self):
        ref = self.v["cp_ref"].get().strip()
        cap = self.v["cp_capture"].get().strip()
        if not ref or not cap:
            messagebox.showwarning("Forge9", "Need reference JSON and capture file.")
            return
        cmd = ["check-positions", ref, cap]
        if self.v["cp_layout"].get().strip(): cmd += ["--layout", self.v["cp_layout"].get().strip()]
        for name, key in (("--stride", "cp_stride"), ("--offset", "cp_offset"),
                          ("--count", "cp_count"), ("--meshlet-slots", "cp_slots"),
                          ("--tolerance", "cp_tolerance"),
                          ("--clip-tolerance", "cp_clip_tolerance"),
                          ("--ndc-limit", "cp_ndc_limit"), ("--top", "cp_top")):
            if self.v[key].get().strip(): cmd += [name, self.v[key].get().strip()]
        if self.b["cp_meshlet_order"].get(): cmd.append("--meshlet-order")
        self.run(cmd)

    def do_pedmeta(self):
        a = self.arc()
        e = self.v["ped_entry"].get().strip()
        if not a or not e: return
        cmd = ["ped-meta", a, e]
        if self.b["ped_variations"].get(): cmd.append("--variations")
        if self.v["ped_part"].get().strip(): cmd += ["--part", self.v["ped_part"].get().strip()]
        if self.v["ped_normal"].get().strip(): cmd += ["--normal", self.v["ped_normal"].get().strip()]
        self.run(cmd)

    def do_wardrobe(self):
        a = self.arc()
        e = self.v["wardrobe_entry"].get().strip()
        if not a or not e: return
        self.run(["wardrobe", a, e])

    def do_objectgraph(self):
        a = self.arc()
        e = self.v["og_entry"].get().strip()
        if not a or not e: return
        cmd = ["object-graph", a, e]
        if self.v["og_tree"].get().strip(): cmd += ["--tree", self.v["og_tree"].get().strip()]
        if self.b["og_census"].get(): cmd.append("--census")
        if self.b["og_json"].get(): cmd.append("--json")
        self.run(cmd)

    def do_serve(self):
        a = self.arc()
        if not a: return
        cmd = ["serve", a]
        if self.v["serve_port"].get().strip(): cmd += ["--port", self.v["serve_port"].get().strip()]
        if self.v["serve_textures"].get().strip(): cmd += ["--textures", self.v["serve_textures"].get().strip()]
        if self.v["serve_dedup"].get().strip(): cmd += ["--dedup", self.v["serve_dedup"].get().strip()]
        if self.b["serve_open"].get(): cmd.append("--open")
        self.run(cmd)

    def do_mod(self, what):
        m = self.v["mod_file"].get().strip()
        if not m: return
        cmd = ["mod", what, m]
        if self.v["mod_archive"].get().strip():
            cmd += ["--archive", self.v["mod_archive"].get().strip()]
        if what == "apply":
            if not self.v["mod_out"].get().strip():
                messagebox.showwarning("Forge9", "Need output .rpf.")
                return
            cmd += ["-o", self.v["mod_out"].get().strip()]
            if self.b["mod_verify"].get(): cmd.append("--verify")
        self.run(cmd)

    def do_make(self):
        o, e = self.v["make_orig"].get().strip(), self.v["make_edit"].get().strip()
        if o and e:
            self.run(["mod", "make", "--path", self.v["make_path"].get() or "0", o, e])

    def test_data(self):
        d = self.v["data"].get().strip()
        if not d:
            messagebox.showwarning("Forge9", "Postavi Data dir prvo.")
            return
        msg = []
        for fname in ("tables.bin", "keys.bin"):
            p = os.path.join(d, fname)
            if os.path.isfile(p):
                msg.append(f"{fname}: {os.path.getsize(p)} B  OK")
            else:
                msg.append(f"{fname}: NEMA")
        messagebox.showinfo("Data provjera", "\n".join(msg))

    # ---------- process runner ----------
    def run(self, args):
        if self.proc and self.proc.poll() is None:
            messagebox.showinfo("Forge9", "A command is already running.")
            return
        exe = self.v["exe"].get().strip() or DEFAULT_EXE
        if not self.v["data"].get().strip() and not os.environ.get("FORGE9_DATA"):
            guess = os.path.join(os.path.dirname(os.path.abspath(exe)), "data")
            if os.path.isdir(guess):
                self.v["data"].set(guess)
        d = self.v["data"].get().strip()
        if args and args[0] not in ("hash", "mod", "--help") and not (
                d and os.path.isfile(os.path.join(d, "tables.bin"))
                and os.path.isfile(os.path.join(d, "keys.bin"))):
            messagebox.showwarning(
                "Forge9",
                "Set 'Data dir' to a folder that contains tables.bin and keys.bin.\n"
                "forge9 can't open archives without them.")
            return
        cmd = [exe]
        if d: cmd += ["--data-dir", d]
        if self.v["dict"].get().strip(): cmd += ["--dict", self.v["dict"].get().strip()]
        cmd += args
        env = os.environ.copy()
        if d: env["FORGE9_DATA"] = d
        self.out.insert("end", "\n$ " + " ".join(f'"{c}"' if " " in c else c for c in cmd) + "\n")
        self.out.see("end")
        self.status.config(text="Running...")
        threading.Thread(target=self._worker, args=(cmd, env), daemon=True).start()

    def _worker(self, cmd, env):
        try:
            flags = subprocess.CREATE_NO_WINDOW if IS_WIN else 0
            self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                         env=env, creationflags=flags)
            for line in iter(self.proc.stdout.readline, b""):
                self.q.put(line.decode("utf-8", "replace"))
            rc = self.proc.wait()
            self.q.put(f"\n[exit code {rc}]\n")
            if rc == 0:
                self.q.put(("status", "Idle"))
            else:
                self.q.put(("status", f"GRESKA (exit {rc})"))
                self.q.put(f"[GRESKA] forge9 je vratio exit code {rc}. Provjeri output iznad.\n")
        except FileNotFoundError:
            self.q.put(f"[error] Can't find '{cmd[0]}'. Set the forge9 exe path above.\n")
            self.q.put(("status", "Error"))
        except Exception as ex:
            self.q.put(f"[error] {ex}\n")
            self.q.put(("status", "Error"))

    def _pump(self):
        try:
            while True:
                m = self.q.get_nowait()
                if isinstance(m, tuple):
                    self.status.config(text=m[1])
                else:
                    self.out.insert("end", m)
                    self.out.see("end")
        except queue.Empty:
            pass
        self.after(50, self._pump)

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()

    def save_out(self):
        p = filedialog.asksaveasfilename(defaultextension=".txt")
        if p:
            with open(p, "w", encoding="utf-8") as f:
                f.write(self.out.get("1.0", "end"))


if __name__ == "__main__":
    App().mainloop()