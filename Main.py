import time
from signal import pause
from gpiozero import Button, LED, DigitalInputDevice, DigitalOutputDevice
import Relay_Hat as RH
import Modbus_Pump as Mod_P
import Navigation as Nav
from Recipe_Storage import Recipe
import subprocess

#Define Global Recipe Parameters
Rec_Parameters = Recipe

#BCM Pin Map To Current Input Pins
Select_button = Button(17)
Up_Button = Button(27)
Dn_Button = Button(22)

#Relay Addresses
P_pump_relay=1
D_pump_relay=4

#Modbus Info
P_pump_address = 1

#Establish Modbus Parameters For First Modbus Pump
P_Pump = Mod_P.Mod_ID(1, 0.00375)

def Start_Up():
	RH.relayOn(P_pump)

#Main Controls of System
#Returned Values Include
#Prime - Parameters = [Revs, Seconds]
#Tune - Revs[]
#Dispense - Recipe Parameters
#Shutdown
def Select():
	
	global Rec_Parameters
	global P_Pump
	
	Results=Nav.navigation_select()
	
	#Filters Results
	if isinstance(Results, str):
		#Prevents String from being parsed
		commandstr = Results
	elif isinstance(Results, tuple):
		#Remove the command string from
		commandstr, *data = Results
	else:
		print("Error, Select did not return expected tuple or string parameters")

	#Determines what data to extract and where to send it
	match commandstr:
		case "Dispense":
			Rec_Parameters = data[0]
			P_Pump.mlperpulse = Rec_Parameters.P_pump_tune
			RunPumps()
		case "Prime":
			Rec_Parameters.P_pump_ml = data[0][0]
			Rec_Parameters.D_pump_ms = data[0][1]
			RunPumps()
		case "Tune":
			P_Pump_Revs = data[0]
			PeristalticPump(True,P_Pump_Revs)
			time.sleep(5)
		case "Shutdown":
			Shutdown()
		case _:
			print("No matching case for menu select")
	
	#Refresh menu after command executed
	#and navigation menu changed without navigation		
	Nav.menu_refresh()
			
#Up Button Pressed - Navigate Menu Up
def Up():
	Nav.navigation_up()

#Down Button Pressed - Navigate Menu Down
def Down():
	Nav.navigation_down()
	
#Run the Pumps
def RunPumps():
	Peristaltic(False,None)
	DiaphragmPump()
	
#Recieve Parameters from RunPump() - Command to Run Modbus Pumps
def PeristalticPump(Tune, Revs):
	if Tune == True:
		Mod_P.motor_target_pulse(P_Pump, Revs)
	#Tune == False	
	else:
		Mod_P.motor_target_pulse(P_Pump,Rec_Parameters.P_pump_ml)
		
#Recieve Parameters from RunPump() - Command to Run Relay Pumps
def DiaphragmPump():
	RH.relayOn(D_Pump_Relay)
	time.sleep(Rec_Parameters.D_pump_ms/1000)
	RH.relayOff(D_Pump_Relay)

#Safely Shutdown System	
def Shutdown():
	RH.relayAlloff()
	subprocess.run(["sudo","shutdown","-h","now"])

#Initial Commands
Start_Up()

#Button Commands	
Select_button.when_pressed = Select
Up_Button.when_pressed = Up
Dn_Button.when_pressed = Down

pause()
