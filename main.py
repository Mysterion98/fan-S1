import revpimodio2
import time
import math
import re
from ClientMqtt import clientMQTT

from datetime import datetime
from backports.zoneinfo import ZoneInfo

def get_time():
    now = datetime.now(ZoneInfo("Europe/Paris"))
    offset = now.utcoffset().total_seconds()
    paris_time = datetime.now(ZoneInfo("Europe/Paris"))

    return paris_time.timestamp()+offset

rpi = revpimodio2.RevPiModIO(autorefresh=True, monitoring=False, debug=True, shared_procimg=True) #monitoring mendatory

rpi.cycletime = 100
print(rpi.cycletime)



fan = {
    "S1":{
      "ID":"S1_FAN",
      "address":["O_3_io3","O_7_io3","O_11_io3","O_17_io3","O_3","O_7"],
      "compactus":["Fan"],
      "h_irrig":[0,900,1800,2700],
      "t_irrig":[300],
      "time_ref":[3600],      
      "seg_period":[[0,0],[0,0]],
      "seg_time_ref":[604800],
      "lock":[0,0,0,0,0],
      "day1":0,
      "day2":0,
      "tempo":1,
    }
}
def init():
    print("hello")

def trouver_intervalle(seg_period, terme):
    # 1) Chercher un intervalle qui contient le terme
    for start, end in seg_period:
        if start <= terme <= end:
            return [start, end]

    # 2) Sinon, chercher le plus proche après (plus petit start > terme)
    plus_proche = None
    for start, end in seg_period:
        if start > terme:
            if plus_proche is None or start < plus_proche[0]:
                plus_proche = [start, end]

    # 3) Si rien trouvé
    return plus_proche if plus_proche is not None else [0, 0]


def update_calendar(day):
    day = day - 3 
    if day < 0:
        day = day + 7
    return day*86400


def cycle_fan(cycle):



    for key,module in cycle.items():     

        fan_day_1 =  rpi.io.fan_day_1.value
        debut = update_calendar(fan_day_1)+8*3600
        fin = update_calendar(fan_day_1)+15*3600
        module["seg_period"][0] = [debut,fin]

        fan_day_2 =  rpi.io.fan_day_2.value
        debut = update_calendar(fan_day_2)+8*3600
        fin = update_calendar(fan_day_2)+15*3600
        module["seg_period"][1] = [debut,fin]

        seg_times = math.floor((get_time()) % module["seg_time_ref"][0])
        seg = trouver_intervalle(module["seg_period"], seg_times)
        # print(module["seg_period"])
        # print(seg_times)
        # print(seg)


        if (seg_times > seg[0] and seg_times < seg[1]) and module["tempo"] == 1:
            for i in range(len(module["address"])):
                rpi.io[module["address"][i]].value = False
            print("Coupure des fans seg" + str(module["address"][0]))
            module["tempo"] = 0
            # print(module["tempo"])
        if not(seg_times > seg[0] and seg_times < seg[1]):
            for j,h_irrig in enumerate(module["h_irrig"]):
                times = math.floor((get_time()) % module["time_ref"][0])
                if times >= h_irrig and times < (h_irrig + module["t_irrig"][0]):
                    # print("h_irrig : " + str(h_irrig))

                    module["lock"][j] = 1
                    if module["tempo"] == 0:
                        
                        for i in range(len(module["address"])):
                            rpi.io[module["address"][i]].value = True
                        print("Allumage des fans " + str(module["address"][0]))
                    module["tempo"] = 1
                else :
                    
                    if module["tempo"] == 1 and module["lock"][j] == 1:
                        # print("time : " + str(times))
                        # print("h_irrig : " + str(h_irrig))
                        # print("h_irrig + t_irrig : " + str(h_irrig + module["t_irrig"][0]) )
                        # print(times >= h_irrig)
                        # print(times < (h_irrig + module["t_irrig"][0]))
                        
                        print(module["address"][0] + " : Extinction fan, h_irrig: " + str(h_irrig) + " time:" + str(times))
                        # print(seg)
                        for i in range(len(module["address"])):
                            rpi.io[module["address"][i]].value = False
                        module["tempo"] = 0
                        module["lock"][j] = 0



def cycleprogram(ct):
    
    cycle_fan(fan)

def programend():

    global cycle_long
    

print("Initialisation ...")
init()
print("Go into cycleloop")
rpi.cycleloop(cycleprogram)
print("Left cycleloop")
rpi.handlesignalend(programend)


        

