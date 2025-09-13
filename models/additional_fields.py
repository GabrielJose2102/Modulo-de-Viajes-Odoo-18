from odoo import models, fields, api

""" class FleetVehicle(models.Model):
    
    Modelo heredado de fleet.vehicle para agregar campos relacionados con el viaje.
   
    _inherit = 'fleet.vehicle'

    #campo para numero de vehiculo tipo char
    vehicle_number = fields.Char(
        string='Número de Vehículo',
        help='Número de identificación del vehículo'
    ) """




class AccountMove(models.Model):
    """
    Modelo heredado de account.move para agregar campos relacionados con el viaje.
    """
    _inherit = 'account.move'

   #campos para agregar el viaje y el vehiculo
    linked_freight = fields.Many2one(
        'travel',
        string='Numero de Viaje',
        help='Viaje relacionado con la factura',
        readonly=True
    )

    """ #campos relacionados con linked_freight
    reference_code_travel = fields.Char(string='Boleto de Viaje')

    #campos relacionados con linked_freight
    vehicle_id = fields.Many2one(
        string='Vehículo',
        related='linked_freight.vehiculo_id',
        readonly=True
    )
    #campos relacionados con linked_freight
    vehicle_type = fields.Char(
        string='Tipo de Vehículo', 
        related='linked_freight.tipo_vehiculo', 
        readonly=True)

    #number vehicle
    vehicle_number = fields.Char(
        string='Número de Vehículo',
        related='linked_freight.vehicle_number',
        readonly=True
    )
    #campos relacionados con linked_freight
    driver_id = fields.Many2one(
        string='Conductor',
        related='linked_freight.chofer_asignado',
        readonly=True
    ) """
    
