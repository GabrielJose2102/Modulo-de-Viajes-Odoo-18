# models/account_move.py
from odoo import models, fields, api
from datetime import datetime

import logging

_logger = logging.getLogger(__name__)

class AccountMove(models.Model):
    _inherit = 'account.move'

    rate_usd = fields.Float(string='Tasa USD', digits=(16, 8), compute='_compute_rate_usd', store=True, default=0.00)

    chofer = fields.Many2one('res.partner', string='Chofer', dominio="[('id', '=', x_viaje_vinculado.chofer_id.id)]")
    cedula = fields.Char(string='Cédula', related='x_viaje_vinculado.doc_chofer', readonly=True)
    tipo_factura = fields.Char(string='Tipo de Factura', readonly=True)

    viaje_relacionado_directo_id = fields.Many2one('gestion.viaje', string='Viaje Relacionado Directo')
    

    @api.onchange('travel_id')
    def _onchange_travel_id(self):
        for record in self:
            record.chofer = record.x_viaje_vinculado.chofer_id.id

    
   
