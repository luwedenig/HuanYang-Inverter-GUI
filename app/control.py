import app.HuanyangDev as HD_VFD
import numpy as np
import csv, time, threading

# include predefined dicts
from app.misc import parity_dict

def try_connect(port,rate,parity,address,tout):
    ''' function for trying to connect to inverter with given settings '''
    print(f"\nConnecting with port: {str(port)}, baudrate: {str(rate)}, parity: {parity_dict[parity]}, address: {str(address)}, timeout: {str(tout)}")
    try: 
        # build object with data
        dev=HD_VFD.HuanyangDev({"port": port, "rate": int(rate), "parity": parity_dict[parity], "address": int(address), "timeout": float(tout)})    
        
        dev.open()
        outp=dev.read_function_data(183)
        dev.close()
        
        if outp==None:
            print('Some device found, but no valid serial number.')
            return None, False
        else:
            print('Received serial number: {}'.format(outp))   
        
        return dev, True
    except Exception as e:
        print('Error while trying to connect: {}'.format(e))
        return None, False

def write_speed(dev, val):
    if dev is not None:
        val = np.round(val,1)
        print('write speed: {} Hz'.format(val)) #{:1.4}
        dev.write_freq(val)
    else:
        print(f"Did not write speed change ({val}), since no connection is available.")


def write_direction(dev, val):
    ''' function for changing (alternating) set direction, starting with 0 (forward)'''
    if dev is None:
        print("Did not write direction change, since no connection is available.")
        return
    print('write dir: {}'.format(val))
    if val=='forward':
        dev.write_control_data(int(0x00)) # direction flag
    else :
        dev.write_control_data(int(0x10)) # direction flag
        
def write_start_stop(dev, val, mode, dire):
    if dev is None:
        print("Did not write start/stop command, since no connection is available.")
        return
    if val: 
        if dire=="backward":
            print('Starting (backward direction)')
            dev.write_control_data(0x11) # start flag (reverse)
        else:
            print('Starting (forward direction)')
            dev.write_control_data(0x01) # start flag
    else: 
        if dire=="backward":
            dev.write_control_data(0x18) # stop flag (reverse)
        else:
            dev.write_control_data(0x08) # stop flag
        print('Stopping ({})'.format(mode))

def write_stopmode(dev, mode):
    ''' function for changing stop mode, starting with 0 (forward) if connected'''
    if dev is not None:
        if mode=='fast stop':
            print('write stopmode: {}'.format(mode))
            dev.write_function_data(26, int(0)) # decelerating stop
        else :
            print('write stopmode: {}'.format(mode))
            out=dev.write_function_data(26, int(1)) # coasting stop

def write_ad_time(dev, t_acc, t_dec):
    ''' function for changing acceleration or deceleration timings '''
    if dev is not None:
        # round and change unit to s (factor 10)
        t_acc=np.round(t_acc,1)*10
        t_dec=np.round(t_dec,1)*10

        # change acceleration timing 1 with PD014
        dev.write_function_data(14,t_acc)
        # change deceleration timing 1 with PD015
        dev.write_function_data(15,t_dec)
    else:
        print("Did not write acc/dec time change, since no connection is available.")


def read_curve_file(filename):
    header = None
    content = None
    try:
        with open(filename, mode="r", newline="") as f:
            input = list(csv.reader(f))
            header = input[0]
            content_str = input[1:]
            content=[]
            for line in content_str:
                line_flt=[]
                for entry in line:
                    line_flt.append(float(entry))
                content.append(line_flt)

    except Exception as e:
        print(f"Could not load file: {e}")

    return header, content
    
def run_curve(dev, content):
    if dev is None:
        print("No device connected, no curve run started.")
    
    def worker():
        t0 = time.perf_counter()
        for t_target, value in content:
            # wait until time is reached
            while (time.perf_counter() - t0) < t_target:
                time.sleep(0.001)  # short sleep for precision

            try:
                write_speed(dev, value)
            except Exception as e:
                print(f"[run_curve] error while writing: {e}")
                break

        print("[run_curve] run done.")
    
    th = threading.Thread(target=worker, daemon=True)
    th.start()
    return th  

