# importing the libraries
import requests 
import pandas as pd
from datetime import datetime

# request function 
def make_request(method, url, headers=None, params=None, data=None):
    try:
        if method == "GET":
            response = requests.get(url, headers=headers, params=params)
        elif method == "POST":
            response = requests.post(url, headers=headers, params=params, json=data)
        elif method == "PUT":
            response = requests.put(url, headers=headers, params=params, json=data)
        else:
            raise ValueError("Invalid HTTP method.")

        # Always return the Response object
        return response
    except requests.exceptions.RequestException as e:
        print(f"An error occurred: {e}")
        return None

# getting the list of instrument, callOptions and putOptions
def gettingInstruments(targetStrike, strikeRange, index, exchange='NSE_FO'):
    try:
        fileUrl = "https://assets.upstox.com/market-quote/instruments/exchange/complete.csv.gz"
        symboldf = pd.read_csv(fileUrl)
        # symboldf.to_csv("masterFile.csv")
        symboldf["expiry"] = pd.to_datetime(symboldf["expiry"]).apply(lambda x: x.date())
        
        df = symboldf[(symboldf.instrument_type == 'OPTIDX') & (symboldf.tradingsymbol.str.startswith(index)) & (symboldf.exchange == exchange) ]
        
        # Get the unique expiry dates and sort them
        expiryList=df['expiry'].unique().tolist()
        expiryList.sort() 
        
        # Get the DataFrame for the third expiry date
        df2 = df[df.expiry==expiryList[0]]
        df2 = df2.sort_values(by='strike')
        
        # Filter the DataFrame for the target strike and the range
        filteredDf = df2[(df2['strike'] >= targetStrike - strikeRange) & 
                            (df2['strike'] <= targetStrike + strikeRange)] 
        
        # Assuming filteredDf is your DataFrame and it has a column named 'instruments_key'
        instrumentKeys = filteredDf['instrument_key'].astype(str).tolist()
        instrumentDict = dict(zip(filteredDf['instrument_key'],filteredDf['tradingsymbol']))
        
        callOptions = filteredDf[filteredDf['option_type'] == "CE"]
        putOptions = filteredDf[filteredDf['option_type'] == "PE"]
        
        return callOptions, putOptions, instrumentKeys
    except Exception as e:
        print(f"Error while getting the instruments : {e}")

# getting the ltp for the instrument
def getLtp(instrument, message):
    try: 
        # message['feeds'][instrument]['ltpc']['ltp']
        return message['feeds'][instrument]['ltpc']['ltp']
    except:
        return 0

# initial orders at 9.15
def getInitialOrders(callOptions, putOptions, targetStrike, userInput, buyQty, qty, lotSize=75, strikeGap=50):
    print("Initial order...")
    df = pd.DataFrame()
    # buy orders
    try:
        # call 
        callOrderRow = callOptions[callOptions['strike'] == targetStrike + (strikeGap * (2 + userInput))] 
        callOrder = {"Instrument Key" : callOrderRow['instrument_key'].iloc[0],
                    "Trading Symbol" : callOrderRow['tradingsymbol'].iloc[0], 
                    "Strike" : callOrderRow['strike'].iloc[0], 
                    "Option Type" : "CE", 
                    "Order Type" : "Buy", 
                    "Quantity" : buyQty * lotSize, 
                    "LTP" : callOrderRow['last_price'].iloc[0], 
                    "State" : "Active", 
                    "LTP (reverse)" : 0, 
                    "PnL" : 0, 
                    "Entry Time" : datetime.now(),
                    "Exit Time" : None, 
                    "Exit Reason" : None
                    }
        # put
        putOrderRow = putOptions[putOptions['strike'] == targetStrike - (strikeGap * (2 + userInput))]
        putOrder = {"Instrument Key" : putOrderRow['instrument_key'].iloc[0],
                    "Trading Symbol" : putOrderRow['tradingsymbol'].iloc[0], 
                    "Strike" : putOrderRow['strike'].iloc[0], 
                    "Option Type" : "PE", 
                    "Order Type" : "Buy", 
                    "Quantity" : buyQty * lotSize, 
                    "LTP" : putOrderRow['last_price'].iloc[0],
                    "State" : "Active", 
                    "LTP (reverse)" : 0, 
                    "PnL" : 0,
                    "Entry Time" : datetime.now(),
                    "Exit Time" : None, 
                    "Exit Reason" : None
                    }
        df = pd.concat([df, pd.DataFrame([callOrder]), pd.DataFrame([putOrder])], ignore_index=True)
    except Exception as e:
        print(f"Error in initial buy orders : {e}")
 
        
    # sell orders
    try:
        for i in range(userInput):
            # call
            callOrderRow = callOptions[callOptions['strike'] == (targetStrike + (strikeGap * (2 + i)))] 
            callOrder = {"Instrument Key" : callOrderRow['instrument_key'].iloc[0],
                    "Trading Symbol" : callOrderRow['tradingsymbol'].iloc[0], 
                    "Strike" :callOrderRow['strike'].iloc[0], 
                    "Option Type" : "CE", 
                    "Order Type" : "Sell", 
                    "Quantity" : qty * lotSize, 
                    "LTP" : callOrderRow['last_price'].iloc[0], 
                    "State" : "Active", 
                    "LTP (reverse)" : 0, 
                    "PnL" : 0, 
                    "Entry Time" : datetime.now(),
                    "Exit Time" : None, 
                    "Exit Reason" : None
                    }
            # put 
            putOrderRow = putOptions[putOptions['strike'] == targetStrike - (strikeGap * (2 + i))]
            putOrder = {"Instrument Key" : putOrderRow['instrument_key'].iloc[0],
                    "Trading Symbol" : putOrderRow['tradingsymbol'].iloc[0], 
                    "Strike" : putOrderRow['strike'].iloc[0], 
                    "Option Type" : "PE", 
                    "Order Type" : "Sell", 
                    "Quantity" : qty * lotSize, 
                    "LTP" : putOrderRow['last_price'].iloc[0], 
                    "State" : "Active", 
                    "LTP (reverse)" : 0, 
                    "PnL" : 0, 
                    "Entry Time" : datetime.now(),
                    "Exit Time" : None, 
                    "Exit Reason" : None
                    }
            
            df = pd.concat([df, pd.DataFrame([callOrder]), pd.DataFrame([putOrder])], ignore_index=True)
    except Exception as e:
        print(f"Error in intiial sell orders : {e}")
    return df

# ltp 
def ordersDfLtp(orders, message):
    try:
        condition1 = (orders['LTP'] == 0)
        orders.loc[condition1, 'LTP'] = orders.loc[condition1].apply(lambda row: getLtp(row['Instrument Key'], message), axis=1)

        condition2 = (orders['State'] != 'Exit' )
        orders.loc[condition2, 'LTP (reverse)'] = orders.loc[condition2].apply(
        lambda row: row['LTP (reverse)'] if (new_val := getLtp(row['Instrument Key'], message)) == 0 else new_val, 
        axis=1)
        
        condition3 = (orders['LTP (reverse)'] == 0) & (orders['State'] == 'Exit')
        orders.loc[condition3, 'LTP (reverse)'] = orders.loc[condition2].apply(lambda row: getLtp(row['Instrument Key'], message), axis=1)

        return orders 
    except Exception as e:
        print(f"Error in LTP : {e}")

# positive atm move 
def positiveMoveAtm(orders, putOptions, lotSize, qty, strikeGap=50):
    try:
        # call options update 
        conditionCE = ( (orders['Option Type'] == "CE") & (orders['Order Type'] == "Sell") & (orders['State'] != "Exit"))
        minCE = orders.loc[conditionCE, "Strike"].min()
        # call options update 
        orders.loc[(orders['Strike'] == minCE) & (orders['State'] != "Exit"), 'Exit Time'] = datetime.now()
        orders.loc[(orders['Strike'] == minCE) & (orders['State'] != "Exit"), 'Exit Reason'] = "ATM Moved Upward"
        orders.loc[(orders['Strike'] == minCE) & (orders['State'] != "Exit"), 'State'] = "Exit"
        
        orders.loc[(orders['Order Type'] == "Buy") & (orders['Option Type'] == "CE"), 'Quantity'] -= lotSize
        orders.loc[(orders['Order Type'] == "Buy") & (orders['Option Type'] == "CE"), 'State'] = "Updated"
        
        # creating a reverse order for the call option buy ---> easy pnl calculation 
        callOrderRow = orders[(orders['Order Type'] == "Buy") & (orders['Option Type'] == "CE")]
        
        callOrder = {"Instrument Key" : callOrderRow['Instrument Key'].iloc[0],
                    "Trading Symbol" : callOrderRow['Trading Symbol'].iloc[0], 
                    "Strike" : callOrderRow['Strike'].iloc[0], 
                    "Option Type" : "CE", 
                    "Order Type" : "BuyR", 
                    "Quantity" : qty * lotSize, 
                    "LTP" : callOrderRow['LTP'].iloc[0], 
                    "State" : "Exit", 
                    "LTP (reverse)" : 0, 
                    "PnL" : 0, 
                    "Entry Time" : callOrderRow['Entry Time'].iloc[0],
                    "Exit Time" : datetime.now(), 
                    "Exit Reason" : "ATM Moved Upward"
                    }
        
        orders = pd.concat([orders, pd.DataFrame([callOrder])], ignore_index=True)

        
        
        # put options update 
        conditionPE = ( (orders['Option Type'] == "PE") & (orders['Order Type'] == "Sell") & (orders['State'] != "Exit"))
        minPE = orders.loc[conditionPE, "Strike"].min()
        maxPE = orders.loc[conditionPE, "Strike"].max()
        
        orders.loc[(orders['Strike'] == minPE) & (orders['State'] != "Exit"), 'Exit Time'] = datetime.now()
        orders.loc[(orders['Strike'] == minPE) & (orders['State'] != "Exit"), 'Exit Reason'] = "ATM Moved Upward"
        orders.loc[(orders['Strike'] == minPE) & (orders['State'] != "Exit"), 'State'] = "Exit"
        
        putOrderRow = putOptions[putOptions['strike'] == (maxPE + strikeGap) ]
        
        # print(getLtp(putOrderRow['instrument_key'].iloc[0], message))
        putOrder = {"Instrument Key" : putOrderRow['instrument_key'].iloc[0],
                    "Trading Symbol" : putOrderRow['tradingsymbol'].iloc[0], 
                    "Strike" : putOrderRow['strike'].iloc[0], 
                    "Option Type" : "PE", 
                    "Order Type" : "Sell", 
                    "Quantity" : qty * lotSize, 
                    "LTP" : 0, 
                    "State" : "Active", 
                    "LTP (reverse)" : 0, 
                    "PnL" : 0, 
                    "Entry Time" : datetime.now(),
                    "Exit Time" : None, 
                    "Exit Reason" : None
                    }
        
        # print(f"New Put Order : ", putOrder)
        # putOrder = pd.DataFrame(putOrder)
        orders = pd.concat([orders, pd.DataFrame([putOrder])], ignore_index=True)
        return orders
    except Exception as e:
        print(f"Error in postiive movement in atm : {e}")
        
# negative move in the atm
def negativeMoveAtm(orders, callOptions, qty, lotSize, strikeGap=50):
    try:
        # put options update 
        conditionPE = ( (orders['Option Type'] == "PE") & (orders['Order Type'] == "Sell") & (orders['State'] != "Exit"))
        maxPE = orders.loc[conditionPE, "Strike"].max()
        # put options update 
        orders.loc[(orders['Strike'] == maxPE) & (orders['State'] != "Exit"), 'Exit Time'] = datetime.now()
        orders.loc[(orders['Strike'] == maxPE) & (orders['State'] != "Exit"), 'Exit Reason'] = "ATM Moved Downward"
        orders.loc[(orders['Strike'] == maxPE) & (orders['State'] != "Exit"), 'State'] = "Exit"
        
        orders.loc[(orders['Order Type'] == "Buy") & (orders['Option Type'] == "PE"), 'Quantity'] -= lotSize
        orders.loc[(orders['Order Type'] == "Buy") & (orders['Option Type'] == "PE"), 'State'] = "Updated"
        
        #creating a reverse order for the put option buy ---> easy pnl calculation 
        putOrderRow = orders.loc[(orders['Order Type'] == "Buy") & (orders['Option Type'] == "PE")]
        putOrder = {"Instrument Key" : putOrderRow['Instrument Key'].iloc[0],
                    "Trading Symbol" : putOrderRow['Trading Symbol'].iloc[0], 
                    "Strike" : putOrderRow['Strike'].iloc[0], 
                    "Option Type" : "PE", 
                    "Order Type" : "BuyR", 
                    "Quantity" : qty * lotSize, 
                    "LTP" : putOrderRow['LTP'].iloc[0], 
                    "State" : "Exit", 
                    "LTP (reverse)" :0, 
                    "PnL" : 0, 
                    "Entry Time" : putOrderRow['Entry Time'].iloc[0],
                    "Exit Time" : datetime.now(), 
                    "Exit Reason" : "ATM Moved Downward"
                    }
        orders = pd.concat([orders, pd.DataFrame([putOrder])], ignore_index=True)
        
        # call options update 
        conditionCE = ( (orders['Option Type'] == "CE") & (orders['Order Type'] == "Sell") & (orders['State'] != "Exit"))
        maxCE = orders.loc[conditionCE, "Strike"].max()
        
        orders.loc[(orders['Strike'] == maxCE) & (orders['State'] != "Exit"), 'Exit Time'] = datetime.now()
        orders.loc[(orders['Strike'] == maxCE) & (orders['State'] != "Exit"), 'Exit Reason'] = "ATM Moved Downward"
        orders.loc[(orders['Strike'] == maxCE) & (orders['State'] != "Exit"), 'State'] = "Exit"
        
        minCE = orders.loc[conditionCE, "Strike"].min()
        
        callOrderRow = callOptions[callOptions['strike'] == (minCE - strikeGap)]
        callOrder = {"Instrument Key" : callOrderRow['instrument_key'].iloc[0],
                    "Trading Symbol" : callOrderRow['tradingsymbol'].iloc[0], 
                    "Strike" : callOrderRow['strike'].iloc[0], 
                    "Option Type" : "CE", 
                    "Order Type" : "Sell", 
                    "Quantity" : qty * lotSize, 
                    "LTP" : 0, 
                    "State" : "Active", 
                    "LTP (reverse)" : 0, 
                    "PnL" : 0, 
                    "Entry Time" : datetime.now(),
                    "Exit Time" : None,
                    "Exit Reason" : None
                    }
        # print(f"New Call Order : {callOrder} ")
        orders = pd.concat([orders, pd.DataFrame([callOrder])], ignore_index=True)
        return orders
    except Exception as e:
       print(f"Error in negative movement in atm : {e}")
        
# pnl Calculations 
def pnlCalculationContinuous(orders, message):
    try:
        orders = ordersDfLtp(orders=orders, message=message)
        
        condition1 = condition1 = (orders['Order Type'] == "Buy") & (orders['State'] != "Exit") 
        orders.loc[condition1, 'PnL'] = orders.loc[condition1].apply(
            lambda row: (row['LTP (reverse)'] - row['LTP']) * row['Quantity'], axis=1
        )
        
        condition2 = (orders['Order Type'] == "Sell") & (orders['State'] != "Exit") 
        orders.loc[condition2, 'PnL'] = orders.loc[condition2].apply(
            lambda row: (row['LTP'] - row['LTP (reverse)'] ) * row['Quantity'], axis=1
        ) 
        
        if 'BuyR' in orders['Order Type'].tolist():
            condition3 = (orders['Order Type'] == "BuyR") & (orders['State'] == "Exit") 
            orders.loc[condition3, 'PnL'] = orders.loc[condition3].apply(
                lambda row: (row['LTP (reverse)'] - row['LTP']) * row['Quantity'], axis=1
            )
        else:
            pass
        
        return orders

    except Exception as e:
        print(f"The error in continuous pnl calculation : {e}")


def pnlCalculation(orders, message):
    # pnl calculation
    orders = ordersDfLtp(orders=orders, message=message)
    
    condition1 = (orders['Order Type'] == "Buy") & (orders['State'] == "Exit") 
    orders.loc[condition1, 'PnL'] = orders.loc[condition1].apply(
        lambda row: (row['LTP (reverse)'] - row['LTP']) * row['Quantity'], axis=1
    )

    condition3 = (orders['Order Type'] == "BuyR") & (orders['State'] == "Exit") 
    orders.loc[condition3, 'PnL'] = orders.loc[condition3].apply(
        lambda row: (row['LTP (reverse)'] - row['LTP']) * row['Quantity'], axis=1
    )
    
    condition2 = (orders['Order Type'] == "Sell") & (orders['State'] == "Exit") 
    orders.loc[condition2, 'PnL'] = orders.loc[condition2].apply(
        lambda row: (row['LTP'] - row['LTP (reverse)']) * row['Quantity'], axis=1
    )
    
    condition4 = (orders['Order Type'] == "SellR") & (orders['State'] == "Exit") 
    orders.loc[condition4, 'PnL'] = orders.loc[condition4].apply(
        lambda row: (row['LTP'] - row['LTP (reverse)']) * row['Quantity'], axis=1
    )
    # orders['PnL'] = orders['PnL'] * orders['Quantity']
    
    # pnl = orders['PnL'].sum()
    return orders

# exit options 
def exitOptions(orders, reason, message):
    try:
        # condition - if the state is not exit
        condition = (orders['State'] != "Exit")
        
        orders.loc[condition, "Exit Time"] = datetime.now()  # exit time entered
        orders.loc[condition, "Exit Reason"] = reason # exit reason
        orders.loc[condition, "State"] = "Exit" # set the state as exit 
        
        # pnl calculation
        orders = pnlCalculation(orders=orders, message=message)
        return orders
    except Exception as e:
        print(f"Error in exit options : {e}")