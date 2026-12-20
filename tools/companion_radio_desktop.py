"""Operator-local live USB console. No network listener or firmware operation."""
import argparse
import json
import queue
import threading
from pathlib import Path
from companion_usb_manager import list_usb, session


def launch():
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox
    root=tk.Tk()
    root.title("Z-Link UVL · Radio Console 0.2.62")
    root.geometry("640x570")
    root.minsize(450,480)
    bg,fg,accent="#101b22","#f4f7f6","#b5ef68"
    root.configure(bg=bg)
    style=ttk.Style(root)
    style.theme_use("clam")
    style.configure(".",background=bg,foreground=fg,fieldbackground="#22313a",font=("Segoe UI",11))
    style.configure("TButton",padding=8)
    style.configure("TCombobox",fieldbackground="#22313a",foreground=fg)
    style.map("TCombobox",fieldbackground=[("readonly","#22313a")],foreground=[("readonly",fg)])
    frame=ttk.Frame(root,padding=18)
    frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="Z-LINK RADIO",font=("Segoe UI",20,"bold")).pack(anchor="w")
    ttk.Label(frame,text="Stock TYT · USB CI-T 03 · READ ONLY").pack(anchor="w")
    state=tk.StringVar(value="Disconnected")
    freq=tk.StringVar(value="—")
    detail=tk.StringVar(value="No readback")
    ttk.Label(frame,textvariable=state,wraplength=540).pack(anchor="w",pady=(12,0))
    ttk.Label(frame,textvariable=freq,foreground=accent,font=("Segoe UI",28,"bold")).pack(anchor="w")
    ttk.Label(frame,textvariable=detail).pack(anchor="w",pady=(0,12))
    port=tk.StringVar()
    confirmed=tk.BooleanVar(value=False)
    count=tk.StringVar(value="30")
    interval=tk.StringVar(value="1")
    line=ttk.Frame(frame)
    line.pack(fill="x")
    ttk.Label(line,text="USB port").pack(side="left")
    ports=ttk.Combobox(line,textvariable=port,state="readonly",width=15)
    ports.pack(side="left",padx=8)
    def refresh():
        try:
            found=list_usb()
            ports["values"]=found
            port.set(found[0] if len(found)==1 else "")
            confirmed.set(False)
            state.set("Select verified normal-mode TYT port" if found else "No matching USB serial interface")
        except Exception as exc:
            state.set("USB enumeration unavailable: "+str(exc))
    refresh_button=ttk.Button(line,text="Refresh ports",command=refresh)
    refresh_button.pack(side="left")
    settings=ttk.Frame(frame)
    settings.pack(fill="x",pady=8)
    ttk.Label(settings,text="Samples").pack(side="left")
    count_input=ttk.Entry(settings,textvariable=count,width=5)
    count_input.pack(side="left",padx=5)
    ttk.Label(settings,text="Interval (s)").pack(side="left")
    interval_input=ttk.Entry(settings,textvariable=interval,width=5)
    interval_input.pack(side="left",padx=5)
    ttk.Label(frame,text="Confirm normal stock CI-T, single VFO, CPS/CHIRP closed,\nall automatic TX disabled. Do not press PTT; use TX inhibit if available.").pack(anchor="w")
    check=ttk.Checkbutton(frame,text="I have checked the radio and confirmed these conditions",variable=confirmed)
    check.pack(anchor="w",pady=6)
    buttons=ttk.Frame(frame)
    buttons.pack(fill="x")
    events=queue.Queue()
    worker=None
    cancel=None
    report=None
    closing=False
    def lock(active):
        for widget in (refresh_button,physical,demo,check,count_input,interval_input):
            widget.configure(state="disabled" if active else "normal")
        ports.configure(state="disabled" if active else "readonly")
        stop_button.configure(state="normal" if active else "disabled")
        save_button.configure(state="normal" if not active and report is not None else "disabled")
    def begin(sim):
        nonlocal worker,cancel,report
        if worker is not None:
            return
        try:
            n=int(count.get())
            step=float(interval.get())
            if not 1<=n<=120 or not .5<=step<=5:
                raise ValueError("Use 1–120 samples and 0.5–5 seconds")
            selected=port.get()
            approved=confirmed.get()
            if not sim and (not selected or not approved):
                raise ValueError("Select port and confirm radio conditions first")
        except ValueError as exc:
            messagebox.showerror("Start rejected",str(exc))
            return
        report=None
        cancel=threading.Event()
        freq.set("—")
        detail.set("No readback")
        state.set("Simulation starting" if sim else "Opening supervised USB session")
        def work():
            try:
                result=session(selected,n,step,confirmed=approved,demo=sim,stop=cancel,emit=events.put)
                events.put({"state":"finished","report":result})
            except Exception as exc:
                events.put({"state":"failed","error":str(exc)})
        worker=threading.Thread(target=work,daemon=False)
        lock(True)
        worker.start()
    def stop():
        if cancel:
            cancel.set()
            state.set("Stopping after current bounded read…")
    def save():
        if report is None:
            return
        dest=filedialog.asksaveasfilename(defaultextension=".json",filetypes=[("JSON report","*.json")])
        if not dest:
            return
        try:
            with Path(dest).open("x",encoding="utf-8") as f:
                json.dump(report,f,indent=2,allow_nan=False)
                f.write("\n")
            state.set("Report saved; import in PWA Radio Console")
        except OSError as exc:
            messagebox.showerror("Save failed (existing file will not be overwritten)",str(exc))
    physical=ttk.Button(buttons,text="Start USB",command=lambda:begin(False))
    physical.pack(side="left")
    demo=ttk.Button(buttons,text="Demo",command=lambda:begin(True))
    demo.pack(side="left",padx=5)
    stop_button=ttk.Button(buttons,text="Stop",command=stop,state="disabled")
    stop_button.pack(side="left")
    save_button=ttk.Button(frame,text="Export capture JSON",command=save,state="disabled")
    save_button.pack(anchor="w",pady=12)
    ttk.Label(frame,text="Bluetooth: discovery only via observer_sync.py.\nNo tune, PTT, mode read, radio GPS or firmware commands.",wraplength=540).pack(anchor="w")
    def pump():
        nonlocal worker,report
        try:
            while True:
                event=events.get_nowait()
                if "sample" in event:
                    row=event["sample"]
                    sim=event["state"]=="simulation"
                    freq.set(f'{row["frequency_hz"]/1e6:.6f} MHz')
                    detail.set(f'Sample {row["sample"]} · '+("simulated" if sim else f'{row["response_ms"]:.1f} ms host latency'))
                    state.set("Stopping after current read" if cancel.is_set() else "SIMULATION" if sim else "USB readback · session active")
                elif event["state"]=="finished":
                    report=event["report"]
                    s=report["summary"]
                    state.set(("Simulation" if report["simulation"] else "USB")+" closed · "+("complete" if s["complete"] else "stopped: "+str(s["error"])))
                elif event["state"]=="failed":
                    state.set("Session closed: "+event["error"])
        except queue.Empty:
            pass
        if worker is not None and not worker.is_alive():
            worker.join()
            worker=None
            confirmed.set(False)
            lock(False)
        if closing and worker is None:
            root.destroy()
            return
        root.after(75,pump)
    def close():
        nonlocal closing
        closing=True
        stop()
    root.protocol("WM_DELETE_WINDOW",close)
    root.after(75,pump)
    root.mainloop()


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--list-ports",action="store_true",help="USB enumeration only; do not open ports")
    a=p.parse_args()
    if a.list_ports:
        print(json.dumps({"matching_ports":list_usb(),"radio_io":False}))
    else:
        launch()
