from odoo import models, fields, api

class TravelExpenseLine(models.Model):
    _name = 'travel.expense.line'
    _description = 'Línea de Gasto de Viaje'
    _order = 'sequence'

    travel_id = fields.Many2one('gestion.viaje', string='Referencia del Viaje', required=True, ondelete='cascade')
    sequence = fields.Integer(string='Secuencia', default=10)

    product_id = fields.Many2one(
        'product.product', 
        string='Producto', 
        domain=[('can_be_expensed', '=', True)], 
        required=True
    )
    name = fields.Text(string='Descripción', required=True)
    product_qty = fields.Float(string='Cantidad', digits='Product Unit of Measure', default=1.0)
    price_unit = fields.Float(string='Precio Unitario', required=True, digits=(16, 4))
    price_subtotal = fields.Float(string='Subtotal', digits=(16, 4), compute='_compute_amount', store=True)
    currency_id = fields.Many2one('res.currency', related='travel_id.currency_id', store=True, readonly=True)

    # Supongamos que el producto tiene una cuenta contable asociada directamente
    account_id = fields.Many2one('account.account', string='Cuenta Contable', related='product_id.property_account_expense_id')
    invoiced = fields.Boolean(string='Facturado', default=False)

    taxes_id = fields.Many2many('account.tax', string='Impuestos')
    discount = fields.Float(string='Descuento (%)', digits='Discount', default=0.0)

    company_id = fields.Many2one('res.company', related='travel_id.company_id', store=True, readonly=True)
    state = fields.Selection(related='travel_id.estado_viaje', store=True, readonly=True)

    @api.depends('product_qty', 'price_unit', 'discount', 'taxes_id')
    def _compute_amount(self):
        for line in self:
            price = line.price_unit * (1 - (line.discount or 0.0) / 100.0)
            taxes = line.taxes_id.compute_all(price, line.currency_id, line.product_qty, product=line.product_id, partner=line.travel_id.cliente_id)
            line.price_subtotal = taxes['total_excluded']

    # Supongamos que el producto tiene una cuenta contable asociada directamente
    account_id = fields.Many2one('account.account', string='Cuenta Contable', related='product_id.property_account_expense_id')