"""Jay Reconcile standalone launcher. Producer: Jay."""
import argparse,threading,webbrowser
from app import Handler,ThreadingHTTPServer

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,default=0);parser.add_argument('--no-browser',action='store_true');args=parser.parse_args()
    server=ThreadingHTTPServer(('127.0.0.1',args.port),Handler)
    url=f'http://127.0.0.1:{server.server_port}/'
    if args.no_browser:
        server.serve_forever();return
    import tkinter as tk
    from tkinter import ttk
    root=tk.Tk();root.title('Jay Reconcile · 製作人 Jay');root.geometry('440x230');root.resizable(False,False)
    ttk.Label(root,text='◆ Jay Reconcile',font=('Segoe UI',22,'bold')).pack(pady=(22,10))
    ttk.Label(root,text='門市結算逐筆對帳 · 製作人 Jay').pack()
    ttk.Label(root,text='使用期間請保留此視窗，關閉即停止服務。').pack(pady=12)
    ttk.Button(root,text='開啟對帳介面',command=lambda:webbrowser.open(url)).pack()
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    root.after(300,lambda:webbrowser.open(url))
    def close():
        server.shutdown();server.server_close();root.destroy()
    root.protocol('WM_DELETE_WINDOW',close);root.mainloop()
if __name__=='__main__':main()
