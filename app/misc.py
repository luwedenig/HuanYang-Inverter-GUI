import serial
import csv

''' Dicts and Lists as a Database '''

# dict of parity parameters for readable input
parity_dict={"none": serial.PARITY_NONE,
             "even": serial.PARITY_EVEN,
             "space": serial.PARITY_SPACE,
             "odd": serial.PARITY_ODD,
             "mark": serial.PARITY_MARK,
             "names": serial.PARITY_NAMES}

# lists for standard connection paramters ["Name","Parameter entry 1","Parameter entry 2"...]
cnctpar_list=[["Port", "COM3", "COM1", "COM2", "COM4"],
             ["Baud", "9600", "19200", "38400"],
             ["Parity",*parity_dict.keys()],
             ["Address", "1", "2"],
             ["Timeout","0.1", "0.2", "0.05"]]

font_heading=('Helvetica','12','bold')
font_small=('Helvetica','6')

# dict for live data, with scheme
# label: [Runtime variable, unit, factor]
meas_func_dict={#"rpm": [3,"(1)", 1],
                "Freq(out)": [1, "Hz", 1/100],
                "Freq(target)": [0, "Hz", 1/100], 
                "Current": [2, "A", 1], 
                "DC_Voltage": [4, "V", 1/10], 
                "AC_Voltage": [5, "V", 1/10],
                #"Temp": [7, "°C", 1] 
                }

stop_mode_list=["fast stop", "coast down"]

# read in list for default pd vavlues
pd_default_list=[]
with open("app/defaults.csv", "r", newline='') as csvdat:
    reader = csv.reader(csvdat)
    for zeile in reader: pd_default_list.append(zeile)

# init list for pd labels
pd_number_list=[]
for i in range(183):
    pd_number_list.append("PD{:003}".format(i))