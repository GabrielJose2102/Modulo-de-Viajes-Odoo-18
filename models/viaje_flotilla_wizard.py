from odoo import models, fields, api
from odoo.exceptions import UserError
import logging

_logger = logging.getLogger(__name__)

class ViajeFlotillaWizard(models.TransientModel):
    _name = 'viaje.flotilla.wizard'
    _description = 'Registro de llegada de vehículo vinculado a viaje'

    vehiculo_id = fields.Many2one('fleet.vehicle', string='Vehículo asignado', required=True)
    viaje_id = fields.Many2one('gestion.viaje', string='Viaje vinculado', readonly=True)
    destino = fields.Char(string='Destino del viaje')
    chofer = fields.Char(string='Chofer asignado')
    combustible = fields.Many2one('fuel.control', string='Control de combustible vinculado')
    kilometraje = fields.Float(string='Kilometraje', required=True)
    combustible = fields.Float(string='Combustible (litros)', required=True)
    combustible2do = fields.Float(string='Combustible 2do Tanque (litros)', required=False)
    horas_recorridas = fields.Float(string='Horas', required=True)
    descripcion = fields.Text(string='Descripción', required=False)

    def registrar_datos(self):
        self.ensure_one()

        vehiculo = self.vehiculo_id
        viaje = self.viaje_id
        estado_vehiculo = vehiculo.estado_transito
        estado_viaje = viaje.estado_viaje if viaje else None

        if self.kilometraje <= 0 or self.combustible < 0 or self.horas_recorridas < 0:
            raise UserError("Todos los valores deben ser positivos.")

        vehiculo.write({
            'odometer': self.kilometraje,
            'horas_vehiculo': self.horas_recorridas,
        })

        def registrar_salida():
            self.env['fleet.arrival.log'].create({
                'fecha_registro': fields.Datetime.now(),
                'vehiculo_id': vehiculo.id,
                'viaje_id': viaje.id if viaje else False,
                'kilometraje_salida': self.kilometraje,
                'combustible_salida': self.combustible,
                'combustible_salida2do': self.combustible2do,
                'horas_salida': self.horas_recorridas,
            })
            vehiculo.write({'estado_transito': 'transito'})
            if viaje:
                viaje.write({
                    'start_km': self.kilometraje,
                    'fuel_start_liters': self.combustible + self.combustible2do,
                    'estado_viaje': 'en_transito',
                })

        def registrar_llegada():
            ultimo_log = self.env['fleet.arrival.log'].search(
                [('vehiculo_id', '=', vehiculo.id)],
                order='fecha_registro desc',
                limit=1
            )
            if not ultimo_log:
                self.env['fleet.arrival.log'].create({
                    'fecha_registro': fields.Datetime.now(),
                    'vehiculo_id': vehiculo.id,
                    'viaje_id': viaje.id if viaje else False,
                    'kilometraje_llegada': self.kilometraje,
                    'combustible_llegada': self.combustible,
                    'combustible_salida2do': self.combustible2do,
                    'horas_vehiculo': self.horas_recorridas,
                })
            else:
                ultimo_log.write({
                    'kilometraje_llegada': self.kilometraje,
                    'combustible_llegada': self.combustible,
                    'combustible_salida2do': self.combustible2do,
                    'horas_vehiculo': self.horas_recorridas,
                })
            vehiculo.write({'estado_transito': 'estacionamiento'})
            if viaje:
                viaje.write({
                    'end_km': self.kilometraje,
                    'fuel_end_liters': self.combustible + self.combustible2do,
                    'estado_viaje': 'finalizado',
                })

        # Lógica principal
        if viaje:
            if estado_viaje == 'espera_salida':
                registrar_salida()
            elif estado_viaje == 'en_transito':
                registrar_llegada()
            else:
                raise UserError(f"Estado de viaje no válido: {estado_viaje}")
        else:
            if estado_vehiculo == 'estacionamiento':
                registrar_salida()
            elif estado_vehiculo == 'transito':
                registrar_llegada()
            else:
                raise UserError(f"Estado del vehículo no válido: {estado_vehiculo}")