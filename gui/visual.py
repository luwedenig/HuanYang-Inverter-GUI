import tkinter as tk
from tkinter import ttk, filedialog
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import sys, time, threading
from datetime import datetime

from gui.external import *

# import other files
sys.path.append('../')
import app.control as capp
from app.misc import * #parity_dict, cnctpar_list, font_heading, meas_func_dict, stop_mode_list
from app.logger import *

class InverterApp:

    ## initialize tk-root and basic information
    def __init__(self):
        # root and name
        self.root = tk.Tk()
        self.root.title("Inverter Controll App v1.4")
        self.root.iconphoto(False, tk.PhotoImage(file="gui/icon.png"))
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        # init notebook basis for tabs
        self.tab_base = ttk.Notebook(self.root)
        self.tab_base.pack(expand=True, fill='both')
        # set tabs for control (first) and parameters (second)
        self.tab_1 = ttk.Frame(self.tab_base)
        self.tab_2 = ttk.Frame(self.tab_base)
        # add tabs to tab basis
        self.tab_base.add(self.tab_1, text="Control and Monitoring")
        self.tab_base.add(self.tab_2, text="Connectivity and Parameters")

        # init device information
        self.dev = None  # object of device-class
        self.con_state = False # boolean state of connection (set or not set)
        self.run_active_state = False # boolean state of curve run is currently done

        # init control vars
        self.speed_var = tk.DoubleVar(value=0) # flaot of speed control (freq)
        self.accel_t_var = tk.DoubleVar(value=1) # acceleration time 1 (PD014) 
        self.decel_t_var = tk.DoubleVar(value=1) # deceleration time 1 (PD015) 
        self.direction_var = tk.StringVar(value="forward") # string of rotation direction 
        self.opr_state = tk.BooleanVar(value=False) # boolean state of operation (stopped or running)
        self.stop_mode_state = tk.StringVar(value=stop_mode_list[0]) # string of stop behaviour
        self.param_number_var=tk.IntVar(value=5) # int of parameter change entries
        self.speed_write_after_id = None # scheduling id for speed write delay

        # init measurement parameters
        self.measuring = False
        self.measure_start_time = None
        self.measure_end_time = None

        # init speed curve file parameters
        self.curve_file_name = tk.StringVar(value="-")
        self.curve_short_name = tk.StringVar(value="-")

        # init connection parameter list from database
        self.cnct_vars = [tk.StringVar(value=ent[1]) for ent in cnctpar_list]

        # start tab visualization
        self.build_network_vis()
        self.build_parameter_vis()
        self.build_control_vis()
        self.build_monitor_vis()

        # run method to disable buttons
        self.toggle_control_state()

        # set flexible widget arangement
        for c in range(self.tab_1.grid_size()[0]): self.tab_1.grid_columnconfigure(c, weight=1)
        #for r, w in enumerate([0, 0, 0, 0, 1]): self.tab_1.grid_rowconfigure(r, weight=w)
        self.tab_1.grid_rowconfigure(self.row_mon+1, weight=1)

        for c in range(self.tab_2.grid_size()[0]): self.tab_2.grid_columnconfigure(c, weight=1)
        #for r, w in enumerate([0, 0, 0, 1]): self.tab_2.grid_rowconfigure(r, weight=w)        
        self.tab_2.grid_rowconfigure(5, weight=1)

    def run(self):
        # set minimum window size
        self.root.minsize(600, 600)
        # start loop
        self.root.mainloop()

    ''' methods for visualization of four areas '''

    def build_network_vis(self):
        ## connectivity area (upper) in second tab
        tab = self.tab_2

        # heading for first parameter section (conncetion)
        ttk.Label(tab, text="Modbus Settings:", font=font_heading).grid(row=0, column=0, columnspan=12, pady=5)

        def add_con_entry(label, col, var, values, row=1):
            ## function for fastly adding entries
            ttk.Label(tab, text=label).grid(row=row, column=col, padx=5, pady=2, sticky='e')
            cb = ttk.Combobox(tab, textvariable=var, values=values, width=10)
            cb.grid(row=row, column=col+1, padx=5, pady=2, sticky='w')

        ## add all entries for connection parameters according to database
        for i, ent in enumerate(cnctpar_list):
            add_con_entry(ent[0]+":",i*2,self.cnct_vars[i],ent[1:])

        # button to start connection function
        self.connect_btn = ttk.Button(tab, text="Connect", command=self.toggle_connection)
        self.connect_btn.grid(row=1, column=len(self.cnct_vars)*2, pady=10, sticky='e')

        # create status LED (gray)
        self.led_canvas = tk.Canvas(tab, width=20, height=20, highlightthickness=0)
        self.led_canvas.grid(row=1, column=len(self.cnct_vars)*2+1, padx=10, sticky='w')
        self.led_id = self.led_canvas.create_oval(2, 2, 18, 18, fill='gray', outline='black')

    def build_parameter_vis(self):
        ## parameter area (lower) in second tab
        tab = self.tab_2

        # heading for first parameter section (conncetion)
        #ttk.Label(tab, text="\n PD Parameters:", font=font_heading).grid(row=2, column=0, columnspan=12, pady=5)

        ttk.Label(tab, text="\n PD Parameter Defaults:", font=font_heading).grid(row=2, column=0, columnspan=6, pady=5)
        self.def_list=VerticalScrolledFrame(self.tab_2)
        self.def_list.grid(row=3, column=0, rowspan=3, columnspan=6, pady=5,sticky='nesw')
        
        for i, entries in enumerate(pd_default_list[1:-1]):
            for j, entry in enumerate(entries):
                ttk.Label(self.def_list.interior, text=entry).grid(row=i, column=j, padx=5, pady=2, sticky='ne')

        ttk.Label(tab, text="\n PD Parameters Modifier:", font=font_heading).grid(row=2, column=6, columnspan=6, pady=5)
        
        # set max number of parameter entries before connection
        self.param_list=VerticalScrolledFrame(self.tab_2)
        self.param_list.grid(row=3, column=6, rowspan=3, columnspan=6, pady=5,sticky='nesw')

        self.parameter_entries_label = ttk.Label(self.param_list.interior, text="Number of adjustable parameters: ")
        self.parameter_entries_label.grid(row=1, column=2, padx=5, pady=2, sticky='e')
        self.parameter_entries_number = ttk.Entry(self.param_list.interior, textvariable=self.param_number_var, width=5)
        self.parameter_entries_number.grid(row=1, column=3, padx=5, pady=2, sticky='w')

    def build_control_vis(self):
        ## control area (upper) in first tab
        tab = self.tab_1
        # set tab heading
        heading_label = ttk.Label(tab, text="Control:", font=font_heading)
        heading_label.grid(row=0, column=0, columnspan=7, pady=5, sticky='n')

        # place frame for speed control field
        self.speedcon_frame = ttk.Frame(tab)
        self.speedcon_frame.grid(row=1, column=0, rowspan=2, columnspan=2, padx=5, pady=5, sticky="nswe")  
        self.speedcon_frame.config(borderwidth=5,relief="solid")     

        # place slider for speed scaling
        self.speed_scale = tk.Scale(self.speedcon_frame, from_=0, to=400, orient='horizontal', length=400, tickinterval=25, label='speed in rpm', showvalue=0,
                                     variable=self.speed_var, command=lambda event: self.speed_change_delay())
        self.speed_scale.grid(row=1, column=0, columnspan=2, padx=10, pady=5, sticky='nswe')
        self.speedcon_frame.grid_columnconfigure(0, weight=1)

        # place entry for speed scaling
        self.speed_entry = ttk.Entry(self.speedcon_frame, width=5)
        self.speed_entry.insert(0,"0")
        self.speed_entry.grid(row=2, column=0, padx=5, pady=5, sticky='e')
        self.set_s_button = ttk.Button(self.speedcon_frame, text='set', command=lambda: self.confirm_speed_entry())
        self.set_s_button.grid(row=2,column=1,padx=5,pady=5,sticky='w')
        self.speed_entry.bind('<Return>', lambda event: self.confirm_speed_entry()) 

        # place file selection widgets
        self.curve_file_frame = ttk.Frame(tab)
        self.curve_file_frame.grid(row=3, column=0, columnspan=2, padx=5, pady=5, sticky="nswe")  
        self.curve_file_btn = ttk.Button(self.curve_file_frame, text= "select curve file" , command=lambda: self._select_curve_file())
        self.curve_file_btn.grid(row=0, column=0, padx=5, pady=5, sticky='w')
        self.curve_file_label = ttk.Label(self.curve_file_frame, textvariable=self.curve_short_name, justify="right")
        self.curve_file_label.grid(row=0, column=1, padx=5, pady=5, sticky='w')
        self.curve_start_btn = ttk.Button(self.curve_file_frame, text= "activate", command= lambda: self._run_curve_file())
        self.curve_start_btn.grid(row=0, column=2, padx=5, pady=5, sticky='e')
        self.curve_file_frame.grid_columnconfigure(0, weight=1)

        # place frame for timing row
        self.timing_frame = ttk.Frame(tab)
        self.timing_frame.grid(row=2, column=3, columnspan=4, padx=5, pady=5, sticky="ne")  
        self.timing_frame.config(borderwidth=5,relief="solid") 

        # place entries for acceleration, deceleration times
        self.accel_entry = ttk.Entry(self.timing_frame, width=5, textvariable=self.accel_t_var)
        self.accel_entry.grid(row=0,column=1, padx=5, pady=5, sticky='e')
        self.decel_entry = ttk.Entry(self.timing_frame, width=5, textvariable=self.decel_t_var)
        self.decel_entry.grid(row=0,column=2, padx=5, pady=5, sticky='w')

        # place label and set button for accel/decel entries
        ttk.Label(self.timing_frame, text="Accel./Decel. time in s").grid(row=0, column=0, padx=5, pady=5, sticky='w')
        self.set_t_button = ttk.Button(self.timing_frame, text='set', command=lambda: self._write_ad_time() )
        self.set_t_button.grid(row=0,column=3, padx=5, pady=5, sticky='e')
        self.accel_entry.bind('<Return>',lambda event: self._write_ad_time())
        self.decel_entry.bind('<Return>',lambda event: self._write_ad_time())

        ## direction radio buttons
        self.operation_frame = ttk.Frame(tab)
        self.operation_frame.grid(row=1, column=3, columnspan=4, padx=5, pady=5, sticky="ne") 
        self.operation_frame.config(borderwidth=5,relief="solid")  

        # place forward button
        self.forward_btn = ttk.Radiobutton(self.operation_frame, text='forward', variable=self.direction_var, value='forward', 
                                           command=lambda: capp.write_direction(self.dev, self.direction_var.get()) )
        self.forward_btn.grid(row=0, column=0, padx=5, pady=5, sticky='e')
        # place backward button
        self.backward_btn = ttk.Radiobutton(self.operation_frame, text='backward', variable=self.direction_var, value='backward', 
                                            command=lambda: capp.write_direction(self.dev, self.direction_var.get()) )
        self.backward_btn.grid(row=0, column=1, padx=5, pady=5, sticky='w')

        # place start/stop toggle
        self.start_stop_btn = ttk.Button(self.operation_frame, text="Start!", command=self.toggle_start_stop)
        self.start_stop_btn.grid(row=0, column=2, padx=5, pady=5, sticky='w')

        # define stop mode drop-down menu, and place it
        self.stop_mode_menu = ttk.Combobox(self.operation_frame, textvariable=self.stop_mode_state, values=stop_mode_list, state='readonly', width=10)
        self.stop_mode_menu.bind("<<ComboboxSelected>>",lambda event: capp.write_stopmode(self.dev, self.stop_mode_state.get()))
        self.stop_mode_menu.grid(row=0, column=3, padx=5, sticky='w')

        # disable start, set ect. buttons if not connected

    def build_monitor_vis(self):
        ### monitor area (lower) in first tab
        tab = self.tab_1
        self.row_mon=4 # reference row for all monitoring widgets

        # Monitoring
        ttk.Label(tab, text="\n Monitoring:", font=font_heading).grid(row=self.row_mon, column=0, columnspan=7, pady=5, sticky='n')
        
        # visualize time window entry
        self.time_window_var = tk.DoubleVar(value=60)  # default: 60s
        timewin_frame = ttk.Frame(tab)
        timewin_frame.grid(row=self.row_mon+1, column=5, columnspan=2, pady=10, sticky="nw")
        ttk.Label(timewin_frame, text="max time window (s)").grid(row=0, column=0, padx=5, sticky='e')
        self.timewin_entry = ttk.Entry(timewin_frame, textvariable=self.time_window_var, width=10)
        self.timewin_entry.grid(row=0, column=1, padx=5 )

        # visualize refresh rate entry
        self.upd_interval_entvar = tk.DoubleVar(value=0.5) # float of monitor refresh rate in seconds
        ttk.Label(timewin_frame, text="update interval (s)").grid(row=1, column=0, padx=5, sticky='e')
        self.updint_entry = ttk.Entry(timewin_frame, textvariable=self.upd_interval_entvar, width=10)
        self.updint_entry.grid(row=1,column=1, padx=5)
        self.updint_entry.bind('<Return>',lambda event: self._change_refreshrate())


        # set values to be measured, init with dummy value
        self.meas_names = list(meas_func_dict.keys())
        self.meas_disp_vars = [tk.StringVar(value="--") for _ in self.meas_names]

        # place frame for measurement column
        self.meas_frame = ttk.Frame(tab)
        self.meas_frame.grid(row=self.row_mon+2, column=5, rowspan=2, columnspan=2, padx=10, pady=20, sticky="se")
        self.meas_frame.config(borderwidth=5,relief="solid")

        # visualize labels in measurement column
        self.meas_value_labels = []
        for i, (label, var) in enumerate(zip(self.meas_names, self.meas_disp_vars)):
            ttk.Label(self.meas_frame, text=label + ":").grid(row=i+1, column=0, sticky="nsew", padx=5, pady=3)
            value_label = ttk.Label(self.meas_frame, textvariable=var, width=10)
            value_label.grid(row=i+1, column=1, sticky="e", padx=5, pady=3)
            self.meas_value_labels.append(value_label)

        # init data lists in dict
        self.meas_lists={}
        self.meas_lists["times"]=[]
        for name in self.meas_names: self.meas_lists[name]=[] 

        # button for saving data
        self.measure_btn = ttk.Button(tab, text="Start Measurement", command=self.toggle_measurement)
        self.measure_btn.grid(row=self.row_mon+1, column=6, pady=10, padx=10, sticky="se")

        # build label for no connection   
        self.conlab_frame = ttk.Frame(tab)
        self.conlab_frame.grid(row=self.row_mon+1, column=0, rowspan=3, columnspan=5, padx=10, pady=10, sticky="nswe")     
        self.conlab_frame.config(borderwidth=5,relief="solid")
        ttk.Label(self.conlab_frame, text="Not connected.",font=('Helvetica','12'), anchor="center").pack()

    ''' methods for updating visualization after successfull connection '''

    def init_upon_connection(self):
        ## set default settings upon connection
        
        # set frequency to 0 and double check
        self.dev.write_freq(0)
        freq_val = self.dev.read_control_data(0)
        if freq_val is not None:
            self.speed_var.set(freq_val/100)
        else:
            print("Warning: Could not read initial frequency value")

        # set direction to forward
        self.direction_var.set('forward')
        capp.write_direction(self.dev,'forward')

        # set acc/dec-time and stop-mode as read
        accel_val = self.dev.read_function_data(14)
        if accel_val is not None:
            self.accel_t_var.set(accel_val/10)
        
        decel_val = self.dev.read_function_data(15)
        if decel_val is not None:
            self.decel_t_var.set(decel_val/10)
        
        stop_mode_val = self.dev.read_function_data(26)
        if stop_mode_val is not None and stop_mode_val < len(stop_mode_list):
            self.stop_mode_state.set(stop_mode_list[stop_mode_val])

        # init additional visualization elements
        self.toggle_control_state()
        self.update_monitor_vis()
        self.update_parameter_vis()

        # init functions for regular refresh of data
        self.refresh_parameter()
        self.refresh_monitor()     
        
    def update_monitor_vis(self):
        tab = self.tab_1
        # destroy label if existing  
        if hasattr(self, "conlab_frame"):
            self.conlab_frame.destroy()        
              
        if hasattr(self, "parameter_entries_label"):
            self.parameter_entries_label.destroy()
            self.parameter_entries_number.destroy()

        # place figure and axes
        fig = Figure(figsize=(5, 3), dpi=100)
        self.ax = fig.add_subplot(111)

        # init emtpty lines dict
        self.lines = {}

        for label in self.meas_names:
            line, = self.ax.plot([], [], label=f"{label} in {meas_func_dict[label][1]}")
            self.lines[label] = line
        self.ax.set_xlabel("Time in s")
        self.ax.set_ylabel("Value")
        self.ax.grid(True)
        self.ax.legend()

        # marker line for measurement visualization
        self.measure_line = self.ax.axvline(x=0, color="red", linestyle="--", linewidth=1.5, visible=False)

        # Canvas for Tkinter
        self.canvas = FigureCanvasTkAgg(fig, master=tab)
        self.canvas.get_tk_widget().grid(row=self.row_mon+1, column=0, rowspan=3, columnspan=5, padx=10, pady=10, sticky="nswe")

    def update_parameter_vis(self):
        ''' build up parameter entries list upon connection '''
        # destroy number entry
        if hasattr(self, "parameter_entries_label"):
            self.parameter_entries_label.destroy()
            self.parameter_entries_number.destroy()

        def read_parameter(row):
            read=self.param_entries[row].get()
            self.param_read[row].set(self.dev.read_function_data(int(read[2:])))

        def write_parameter(row):
            try:
                self.dev.write_function_data(int(self.param_entries[row].get()[2:]), self.param_overwrite[row].get())
            except Exception as e:
                self.param_overwrite[row].set("err")
                print(f"Error while overwriting: {e}")

        def add_param_entry(row):
            ## function for fastly adding entries
            self.paramboxes.append([None]*4)

            self.param_entries.append(tk.StringVar(value=""))
            self.param_read.append(tk.StringVar(value=""))
            self.param_overwrite.append(tk.StringVar(value=""))

            self.paramboxes[row][0] = ttk.Combobox(self.param_list.interior, textvariable=self.param_entries[row], values=pd_number_list,state='readonly', width=10)
            self.paramboxes[row][0].bind("<<ComboboxSelected>>",lambda r=row: read_parameter(row))

            self.paramboxes[row][1] = ttk.Label(self.param_list.interior, textvariable=self.param_read[row], width=10)
            self.paramboxes[row][1].config(borderwidth=5,relief="solid") 

            self.paramboxes[row][2] = ttk.Entry(self.param_list.interior,textvariable=self.param_overwrite[row])
            self.paramboxes[row][2].bind("<Return>",lambda event: write_parameter(row))

            self.paramboxes[row][3] = ttk.Button(self.param_list.interior, text="overwrite",
                                   command=lambda: write_parameter(row))

            for i in range(4): self.paramboxes[row][i].grid(row=row+1, column=i, padx=5, pady=2, sticky='e')

        # create list of list of widgets    
        self.paramboxes=[]

        # create list of parameter entry, read value and overwrite value
        self.param_entries=[]
        self.param_read=[]
        self.param_overwrite=[]

        for i, text in enumerate(["PD Choice", "Read Value", "New Value", ""]): ttk.Label(self.param_list.interior, text=text, anchor="center").grid(row=0, column=i, padx=5, pady=2)
        for i in range(self.param_number_var.get()):
            add_param_entry(i)

        self.refresh_parameter()   

    ''' methods for init regular refresh of parameters and live data '''

    def refresh_parameter(self):
        ''' init regular refresh if connection is established and PD parameter boxes are visualized '''
        # and if no run is currently active
        if self.con_state and hasattr(self, "paramboxes") and not self.run_active_state:
            for i in range(self.param_number_var.get()):
                PD_id=self.param_entries[i].get()
                if PD_id != "":
                    self.param_read[i].set(self.dev.read_function_data(int(PD_id[2:])))

            # init regular refresh (2 s)            
            self.root.after(3000, self.refresh_parameter)

    def refresh_monitor(self):
        ''' init regular refresh if connection is established and plot is visualized '''
        if self.con_state and hasattr(self, "canvas"):
            # create time stamp from starting time
            if not self.meas_lists["times"]:
                self.start_time = time.time()
            t = time.time() - self.start_time
            self.meas_lists["times"].append(t)

            if self.measuring and self.measure_start_time is not None:
                start_rel = self.measure_start_time - self.start_time
                self.measure_line.set_xdata([start_rel, start_rel])  
                self.measure_line.set_visible(True)
            else:
                self.measure_line.set_visible(False)   

            # read set measurement data
            for label in self.meas_names:
                # get settings from dict (in misc.py)
                num, unit, scale = meas_func_dict[label]
                # read current value under respect to the scale
                val = self.dev.read_control_data(num)
                if val is not None:
                    cur_val = float(val) * scale
                    self.meas_lists[label].append(cur_val)
                    self.lines[label].set_data(self.meas_lists["times"], self.meas_lists[label])
                else:
                    # use last value if read fails
                    if self.meas_lists[label]:
                        self.meas_lists[label].append(self.meas_lists[label][-1])

            # read time window
            try:
                win = float(self.time_window_var.get())
            except Exception:
                win = 60.0  # set default if value not accepted or in the moment of input
                self.time_window_var.set(win)

            # set x lims according to window size
            tmin = max(0, t - win) # minimum window size
            self.ax.set_xlim(tmin, t)
            self.ax.relim()
            self.ax.autoscale_view(scalex=False, scaley=True)  # scale only y

            # update plot (fast)
            self.canvas.draw_idle()

            # refresh live data column
            for var, label in zip(self.meas_disp_vars, self.meas_names):
                last_value = self.meas_lists[label][-1]
                unit = meas_func_dict[label][1]
                var.set(f"{last_value:.2f} {unit}")

            # init regular refresh (default 0.5 s)
            self.root.after(int(self.upd_interval_entvar.get()*1000), self.refresh_monitor)

    ''' toggle methods '''

    def speed_change_delay(self):
        ''' cancel previous speed write and schedule new one with 50ms delay '''
        if self.speed_write_after_id:
            self.speedcon_frame.after_cancel(self.speed_write_after_id)
        self.speed_write_after_id = self.speedcon_frame.after(50, lambda: capp.write_speed(self.dev, self.speed_var.get()))

    def _select_curve_file(self):
        ''' open file dialog and set curve file path '''
        filetypes = (('csv files', '*.csv'),('text files', '*.txt'))
        filename_full = filedialog.askopenfilename(title='Select Curve File', initialdir='./data/', filetypes=filetypes)
        if filename_full:
            filename_list = filename_full.split("/")
            self.curve_file_name.set(filename_full)
            self.curve_short_name.set("/".join(filename_list[-3:]))

    def _run_curve_file(self):
        ''' read curve file and start execution '''
        if self.curve_file_name.get() == "-":
            print("No file selected, no curve run started.")
            return
        
        header, content = capp.read_curve_file(self.curve_file_name.get())
        if content is None or len(content) == 0:
            print("Curve file is empty or could not be loaded.")
            return
            
        if content[0] != [0.0, 0.0]: 
            print("Curve does not start at 0, 0. Might lead to irregularities.")

        print(header)
        print(content)

        # set state to prevent other operations
        self.run_active_state = True
        self.toggle_control_state()
        
        def curve_done_callback():
            self.run_active_state = False
            self.toggle_control_state()
            print("Curve execution finished.")
        
        # run curve and call callback when done
        th = capp.run_curve(self.dev, content)
        def wait_for_thread():
            th.join()
            curve_done_callback()
        self.root.after(100, lambda: threading.Thread(target=wait_for_thread, daemon=True).start())

    def _write_ad_time(self):
        ''' wrapper to write acceleration/deceleration time '''
        capp.write_ad_time(self.dev, self.accel_t_var.get(), self.decel_t_var.get())

    def _change_refreshrate(self):
        ''' validate and set refresh rate for monitoring '''
        t_suggest = self.upd_interval_entvar.get() 
        if t_suggest >= 0.05:
            if t_suggest <= 1000:
                # valid value, no action needed
                pass
            else:
                self.upd_interval_entvar.set(1.0)  # reset to 1 second
                print("Update rate too big. Maximum is 1000 s. Reset to 1.0 s.")
        else:
            self.upd_interval_entvar.set(0.05)  # reset to minimum
            print("Update rate too small. Minimum is 0.05 s. Reset to 0.05 s.")

    def confirm_speed_entry(self):
        ''' if speed is locally set in entry field '''
        try:
            self.speed_var.set(self.speed_entry.get())
            capp.write_speed(self.dev, float(self.speed_entry.get()))
        except ValueError:
            print("Invalid speed entry. Please enter a valid number.")
            self.speed_entry.delete(0, tk.END)
            self.speed_entry.insert(0, "0")

    def toggle_control_state(self):
        ''' set control element state (disabled/grey or enabled) according to connection state'''
        state = 'normal' if (self.con_state and not self.run_active_state) else 'disabled'
        for widget in [self.start_stop_btn, self.set_s_button, 
                    self.set_t_button, self.forward_btn, self.backward_btn, self.speed_scale, self.measure_btn]:
            widget.config(state=state)

    def toggle_connection(self):
        ''' closes connection or runs a try to connect '''
        # if already connected do nothing
        if self.con_state:
            self.dev.close()
            print("Disconnected succesfully. \n")
            self.connect_btn.config(text="Connect")
            self.led_canvas.itemconfig(self.led_id, fill='gray', outline='black')
            self.con_state = False
            return

        # else try connection
        dev, status = capp.try_connect(*[ent.get () for ent in self.cnct_vars])

        # if status changed (=successful connection)
        if status:
            print("Connection successful. \n")
            
            # change status led and button text
            self.led_canvas.itemconfig(self.led_id, fill='green')
            self.connect_btn.config(text="Disconnect")

            # change class states
            self.dev = dev
            self.con_state = True

            # open device and load PD parameters
            self.dev.open()
            self.init_upon_connection()

        # else print error and change status led
        else:
            print("Connection failed. \n")
            self.led_canvas.itemconfig(self.led_id, fill='red')

    def toggle_start_stop(self):
        if not self.dev:
            print("Did not start, since no connection is available.")
            return

        # get current operating state and set to opposite 
        running = self.opr_state.get()
        self.opr_state.set(not running)

        # toggle start/stop of device, depending on the stop mode
        capp.write_start_stop(self.dev, not running, self.stop_mode_state.get(), self.direction_var.get())
        
        # change label of button and activity of direction buttons
        self.start_stop_btn.config(text="Stop!" if not running else "Start!")
        self.forward_btn.config(state="disabled" if not running else "normal")
        self.backward_btn.config(state="disabled" if not running else "normal")

    def toggle_measurement(self):
        if not self.measuring:
            # start
            self.measure_start_time = time.time()
            self.measuring = True
            self.measure_btn.config(text="Stop Measurement")
            print("Measurement started...")

            # activate marker line in plot
            
            self.measure_line.set_visible(True)
        else:
            # stop
            self.measure_end_time = time.time()
            self.measuring = False
            self.measure_btn.config(text="Start Measurement")
            print("Measurement stopped, saving...")
            self.measure_line.set_visible(False)

            # find timestamps and data within start and stop-timestamps
            start_rel = self.measure_start_time - self.start_time
            end_rel = self.measure_end_time - self.start_time

            meas_slice = {"times": [], **{name: [] for name in self.meas_names}}
            for i, t in enumerate(self.meas_lists["times"]):
                if start_rel <= t <= end_rel:
                    meas_slice["times"].append(t)
                    for name in self.meas_names:
                        meas_slice[name].append(self.meas_lists[name][i])

            # speichern
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"data/measurements_{timestamp}.csv"
            save_data_to_csv(filename, meas_slice)
            print(f"Data saved to {filename}")

    def on_closing(self):
        ''' delete connection (if established) and quit all tkinter widgets '''
        if self.con_state and self.dev:
            try:
                self.dev.close()
            except Exception:
                pass

        # Hauptloop stoppen
        self.root.quit()
        self.root.destroy()
        sys.exit(0)