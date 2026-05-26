from flask import Blueprint,request,jsonify

from app.clients.controller import create_client, get_quotation_work_queue, create_quotation

client_bp=Blueprint('client_bp',__name__,url_prefix='/api/client')


@client_bp.route('/create',methods=['POST'])
def create_client_route():
    data=request.get_json()
    return create_client(data)

##get clients for assignemnt

@client_bp.route('/get_client',methods=['POST'])
def get_client_route():
    data = request.get_json()
    return get_quotation_work_queue(data)

@client_bp.route('/create_quote',methods=['POST'])
def create_quote_route():
    data = request.get_json()
    return create_quotation(data)