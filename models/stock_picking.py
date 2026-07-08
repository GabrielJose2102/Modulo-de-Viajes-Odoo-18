from odoo import models, fields, api
from datetime import datetime

class StockPicking(models.Model):
    _inherit = 'stock.picking'

    ticket_recarga_id = fields.Many2one('ticket.recarga', string='Ticket de Recarga')
    litros_despachados = fields.Float(string='Litros Despachados')

    @api.onchange('litros_despachados')
    def _onchange_litros_despachados(self):
        if self.ticket_recarga_id:
            self.ticket_recarga_id.litros_recargados = self.litros_despachados
            self.ticket_recarga_id.despachado_por = self.env.user.name
            self.ticket_recarga_id.fecha_despacho = datetime.now()