import requests
from functions import make_request
import time

def getNiftyATM(access_token):

    url = "https://api.upstox.com/v2/market-quote/quotes"
    headers = {"accept": "application/json", "Authorization": f"Bearer {access_token}"}

    # Parameters for the request
    params = {"symbol": "NSE_INDEX|Nifty 50"}

    # Make the GET request
    response = make_request("GET", url, headers=headers, params=params)
    print(response)
    # Check and print the response
    if response.status_code == 200:
        response = response.json()

        close_value = response["data"]["NSE_INDEX:Nifty 50"]["ohlc"]["close"]
        return round(close_value / 50) * 50

# nifty atm from the current message 
def getAtm(message, index, gap):
    try:
        close = message['feeds'][index]['ltpc']['ltp']
        return round(close / gap) * gap
    except Exception as e:
        print(f"Error in {index} : {e}")
        return None
    
def getBNFATM(access_token):
    url = "https://api.upstox.com/v2/market-quote/quotes"
    headers = {"accept": "application/json", "Authorization": f"Bearer {access_token}"}

    # Parameters for the request
    params = {"symbol": "NSE_INDEX|Nifty Bank"}

    # Make the GET request
    response = make_request("GET", url, headers=headers, params=params)

    # Check and print the response
    if response.status_code == 200:
        response = response.json()

        close_value = response["data"]["NSE_INDEX:Nifty Bank"]["ohlc"]["close"]
        return round(close_value / 100) * 100

def getSensexAtm(access_token):
    url = "https://api.upstox.com/v2/market-quote/quotes"
    headers = {"accept": "application/json", "Authorization": f"Bearer {access_token}"}

    # Parameters for the request
    params = {"symbol": "BSE_INDEX|SENSEX"}

    # Make the GET request
    response = make_request("GET", url, headers=headers, params=params)

    # Check and print the response
    if response.status_code == 200:
        response = response.json()

        close_value = response["data"]["BSE_INDEX:SENSEX"]["ohlc"]["close"]
        return round(close_value / 100) * 100

def getFinNiftyATM(access_token):
    url = "https://api.upstox.com/v2/market-quote/quotes"
    headers = {"accept": "application/json", "Authorization": f"Bearer {access_token}"}

    # Parameters for the request
    params = {"symbol": "NSE_INDEX|Nifty Fin Service"}

    # Make the GET request
    response = make_request("GET", url, headers=headers, params=params)

    # Check and print the response
    if response.status_code == 200:
        response = response.json()

        close_value = response["data"]["NSE_INDEX:Nifty Fin Service"]["ohlc"]["close"]
        return round(close_value / 100) * 100