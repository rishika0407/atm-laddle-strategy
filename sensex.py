# importing the libraries 
import upstox_client
import pandas as pd
import upstox_client # connect with upstox 
from datetime import datetime
import time

# importing the function 
from atm import getAtm, getSensexAtm
from functions import gettingInstruments, getInitialOrders, ordersDfLtp, positiveMoveAtm, negativeMoveAtm, pnlCalculation, exitOptions, pnlCalculationContinuous

# access token  -- for now, direct value (change it later)
access_token = "eyJ0eXAiOiJKV1QiLCJrZXlfaWQiOiJza192MS4wIiwiYWxnIjoiSFMyNTYifQ.eyJzdWIiOiIzWENRQUIiLCJqdGkiOiI2ODk0MWY1M2UzYTY5NzQ0NTJiNzIwZTUiLCJpc011bHRpQ2xpZW50IjpmYWxzZSwiaXNQbHVzUGxhbiI6ZmFsc2UsImlhdCI6MTc1NDUzNzgxMSwiaXNzIjoidWRhcGktZ2F0ZXdheS1zZXJ2aWNlIiwiZXhwIjoxNzU0NjA0MDAwfQ.mPpLqrNFgg2958elr0eLoOu9satTJYXVuJI_hOkeoBE"

# getting the target strike or the initial atm of the day 
sensexTargetStrike = getSensexAtm(access_token)
sensexStrikeRange = 800 # change according to the user input
print(f"Target strike for Sensex Index : {sensexTargetStrike}")

# getting the instruments based on strike range and target strike 
sensexCallOptions, sensexPutOptions, instrumentKeys = gettingInstruments(targetStrike=sensexTargetStrike, strikeRange=sensexStrikeRange, index="SENSEX", exchange='BSE_FO')
instrumentKeys = instrumentKeys + ['BSE_INDEX|SENSEX'] # adding the index in the instrument keys for atm
print(instrumentKeys)

# user inputs 
userInput = 3  # no. of strikes he want to sell 
qty = 1  # user input - sellQty
buyQty = qty * 3  # maintaining the 1:3 ratio 

# declaring the variables 
ordersDf = pd.DataFrame()
sensexTrackAtm = sensexTargetStrike
buyTrack = {"CE" : 3, "PE" : 3}
cycle = 1

# profit and loss
stopLoss = -2000
profit = 5000
PNL = 0
pnl = 0
atm_hold = None
atm_hold_time = None

# stopping the streamer function 
def stop_streamer(streamer):
    print("Stopping streamer...")
    streamer.disconnect()

def processMarketData(message):
    global ordersDf, sensexTrackAtm, PNL, buyTrack, streamer, stopLoss, profit, cycle, sensexCallOptions, sensexPutOptions, instrumentKeys, pnl, atm_hold, atm_hold_time
    # print(message)
    currentATM = getAtm(message, index='BSE_INDEX|SENSEX', gap=100)
    print("Current ATM : ", currentATM, "Sensex Target ATM : ", sensexTrackAtm)
    
    # check if ordersDf is empty then initializet the order
    if ordersDf.empty:
        print("Empty")
        ordersDf = getInitialOrders(callOptions=sensexCallOptions, putOptions=sensexPutOptions, targetStrike=sensexTrackAtm, userInput=userInput, buyQty=buyQty, qty=qty, lotSize=20, strikeGap=100)
        print(f"Initialized the orders : {ordersDf.shape}")
        print(ordersDf)
    # after initialization of the order 
    else:
        ordersDf = pnlCalculationContinuous(orders=ordersDf, message=message)
        pnl = ordersDf['PnL'].sum()
        print(f"Continuous PNL : {pnl}")
        
         # check if the continuous pnl is less than the stoploss
        if pnl < stopLoss: 
            print("Stop loss exceeded")
            stop_streamer(streamer=streamer)
            print(f"PNL : {pnl}")
            ordersDf = exitOptions(orders=ordersDf, message=message, reason="PNL exceeded the stop loss")
            ordersDf.to_csv(f"30thth_SENSEX_{cycle}.csv")
        
        # check for the first positive atm movement, atm = s2
        elif currentATM == ( sensexTrackAtm + (2 * 100) ):
            print("ATM Moved Upwards ...!!")
            buyTrack['CE'] -= 1                # update the track for buy orders
            sensexTrackAtm = currentATM        # updating the atm tracking variable for atm movement
            print(f"Sensex Track ATM updated : {sensexTrackAtm}")
            
            # changing the orders according to the atm movement 
            ordersDf = positiveMoveAtm(orders=ordersDf, atm=currentATM, putOptions=sensexPutOptions, message=message)
            print(ordersDf)
            # ordersDf = pnlCalculation(ordersDf, message)
        
        # check for the first negative atm movement, atm = -s2 
        elif currentATM == ( sensexTrackAtm - (2 * 100) ): 
            print("ATM Moved Downwards ...!!")
            sensexTrackAtm = currentATM               # updating the atm tracking variable for atm movement
            buyTrack['PE'] -= 1                       # update the track for buy orders
            print(f"Sensex Track ATM updated : {sensexTrackAtm}")
            # changing the orders according to the atm movement 
            ordersDf = negativeMoveAtm(orders=ordersDf, atm=currentATM, callOptions=sensexCallOptions, message=message)
            print(ordersDf)
            
        # check for positive atm movement after the first movement
        elif currentATM == ( sensexTrackAtm + 100 ) and (buyTrack['CE'] != buyQty or buyTrack['PE'] != buyQty):
            now1 = datetime.now()
            if atm_hold != currentATM:
                atm_hold = currentATM
                atm_hold_time = now1
                print(f"ATM +100 shift detected. Holding for 30 seconds: {atm_hold}")
            elif (now1 - atm_hold_time).total_seconds() >= 30:
                print("ATM +100 confirmed after 30 seconds... proceeding")
                buyTrack['CE'] -= 1
                sensexTrackAtm = currentATM
                print(f"Sensex Track ATM updated : {sensexTrackAtm}")
            
                # changing the orders according to the atm movement 
                ordersDf = positiveMoveAtm(orders=ordersDf, atm=currentATM, putOptions=sensexPutOptions, message=message)   
                print(ordersDf)
                atm_hold = None
                atm_hold_time = None
            else:
                print(f"Holding ATM +100... {30 - int((now1 - atm_hold_time).total_seconds())} seconds remaining")

        # check for negative atm movement after the first movement
        elif currentATM == (sensexTrackAtm - 100 ) and (buyTrack['CE'] != buyQty or buyTrack['PE'] != buyQty):
            now1 = datetime.now()
            if atm_hold != currentATM:
                atm_hold = currentATM
                atm_hold_time = now1
                print(f"ATM -100 shift detected. Holding for 30 seconds: {atm_hold}")
            elif (now1 - atm_hold_time).total_seconds() >= 30:
                print("ATM -100 confirmed after 30 seconds... proceeding")
                sensexTrackAtm = currentATM
                buyTrack['PE'] -= 1
                print(f"Sensex Track ATM updated : {sensexTrackAtm}")
            
                # changing the orders according to the atm movement 
                ordersDf = negativeMoveAtm(orders=ordersDf, atm=currentATM, callOptions=sensexCallOptions, message=message)
                print(ordersDf)
                atm_hold = None
                atm_hold_time = None
            else:
                print(f"Holding ATM -50... {30 - int((now1 - atm_hold_time).total_seconds())} seconds remaining")
        
        now = datetime.now()
        
        # exiting the cycle if buy Track is 0 
        if  buyTrack['PE'] == 0 or buyTrack['CE'] == 0:
            print("Condition Exit because of Buy = 0")
            
            sensexCallOptions, sensexPutOptions, instrumentKeys = gettingInstruments(targetStrike=sensexTrackAtm, strikeRange=sensexStrikeRange, index='SENSEX')
            ordersDf = exitOptions(orders=ordersDf, message=message, reason="Buy order got 0")
            instrumentKeys = instrumentKeys + ['BSE_INDEX|SENSEX']
            
            print(f"The profit for {cycle} is : {ordersDf['PnL'].sum()}")   
            PNL = PNL + ordersDf['PnL'].sum()
            
            # checking if pnl is positive and less than the profit 
            if PNL >= 0 and PNL < profit:
                print("Re-entry")
                print(f"The PNL for cycle {cycle} is :{PNL}")
                ordersDf.to_csv(f"30thth_SENSEX_{cycle}.csv")
                print(ordersDf)
                # stop_streamer(streamer=streamer) 
                buyTrack = {"CE" : 3, "PE" : 3} 
                cycle += 1                    # increasing the cycle number 
                ordersDf = pd.DataFrame()     # setting the ordersDf to dataframe
                stopLoss = -PNL               # setting the stop loss to current PNL 
                  # Start the streamer
                # print(f"Starting streamer for {cycle}")
                # streamer.connect()                # setting the stop loss to current PNL 
                
            # checking if the PNL is greater than the profit for the day
            elif PNL > profit:
                print("Reached today's profit")
                print(f"The PNL is :{PNL}")
                ordersDf.to_csv(f"30thth_SENSEX_{cycle}.csv")   # saving the data of orders 
                print(ordersDf)
                stop_streamer(streamer=streamer)               # stopping the streamer 
            
            # checking if the PNL is less than the loss for the day 
            elif PNL < stopLoss:
                print("Reached today's loss limit")
                print(f"The PNL when stoploss is greater : {PNL}")
                ordersDf.to_csv(f"30thth_SENSEX_{cycle}.csv")     # saving the data of orders
                print(ordersDf)
                stop_streamer(streamer=streamer)            # stopping the streamer 
        
        # checking if the exit all conditions time has reached or not 
        elif now.hour == 15 and now.minute == 15:
            print("Condition Exit because time is 15.15")
            ordersDf = exitOptions(orders=ordersDf, message=message, reason="Time is 15.15")
            ordersDf.to_csv(f"30thth_SENSEX_{cycle}.csv")  # saving the data of orders
            print(ordersDf)
            PNL = PNL + ordersDf['PnL'].sum()
            print(f"PNL is at the exit time : {PNL}")
            stop_streamer(streamer=streamer)
            
# Function to check if it's 9:15 AM and wait until then
def wait_until_start_time():
    print("Starting the wait time function")
    try:
        target_time = datetime.now().replace(hour=9, minute=15, second=0, microsecond=0)
        if datetime.now() > target_time:
            # If current time is past 9:15 AM, start immediately
            return
        while datetime.now() < target_time:
            time.sleep(1)
    except Exception as e:
        print(f"The wait time function error out")

# on message function
def on_message(message):
    # messages.append(message)
    processMarketData(message)

# the main function
def main():
    global streamer
    # Wait until 9:15 AM
    wait_until_start_time()
    configuration = upstox_client.Configuration()

    configuration.access_token = access_token

    streamer = upstox_client.MarketDataStreamerV3(
        upstox_client.ApiClient(configuration), instrumentKeys, mode="ltpc"
    )
    streamer.on("message", on_message)
    
    # Start the streamer
    print("Starting streamer...")
    streamer.connect()

    # timer = threading.Timer(15, stop_streamer, args=(streamer,))
    # timer.start()
    
if __name__ == "__main__":
    main()