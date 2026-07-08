from odoo import models, fields, api
from odoo.exceptions import UserError

class Incentive(models.Model):
    _name = 'gestion.incentivo'
    _inherit = ['mail.thread']
    _description = 'Incentivos'

    name = fields.Char(string='Nombre', required=True)
    description = fields.Text(string='Descripción')
    km_min_incentive = fields.Float(string='Kilómetros Mínimos')
    km_max_incentive = fields.Float(string='Kilómetros Máximos')
    amount_incentive = fields.Float(string='Monto del Incentivo', digits=(16, 4))
    currency_id = fields.Many2one('res.currency', string='Moneda')
    type_vehicle = fields.Many2one('fleet.vehicle.model.category', string='Tipo de Vehículo', required=True)
    category = fields.Char(string='Categoría')
    account_id = fields.Many2one('account.account', string='Cuenta Contable', required=False)
    company_id = fields.Many2one(
        'res.company', 
        string='Compañía', 
        required=True, 
        default=lambda self: self.env.company,
        tracking=True
    )
    