from odoo import models, fields, api
from odoo.exceptions import UserError
import logging

_logger = logging.getLogger(__name__)

class Viaje(models.Model):

    """
    Modelo para la gestión de viajes de transporte.
    
    Este modelo maneja toda la información relacionada con los viajes de transporte,
    incluyendo el seguimiento del estado del viaje, la gestión de combustible,
    el control de gastos, la facturación y los incentivos para los choferes.
    """
    _name = 'gestion.viaje'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Gestión de Viajes'

    ##################################################################################
    #funcion para generar reporte PDF de Viaje
    def imprimir_listado_viajes(self):
        return self.env.ref('travel_management.reporte_viajes_lista_pdf').report_action(self)
    #################################################################################


    #################################################################################
    # Tasa de conversión para moneda extranjera

    currency_id = fields.Many2one(
        'res.currency',
        string='Moneda',
        default=lambda self: self.env.company.currency_id.id,
        required=True
    )

    fecha_tasa = fields.Date(string='Fecha del Viaje')

    rate_usd = fields.Float(
        string='Tasa USD',
        digits=(16, 8),
        compute='_compute_rate_usd',
        store=True,
        default=0.00,
        readonly=False
    )

    @api.depends('currency_id', 'fecha_tasa')
    def _compute_rate_usd(self):
        company = self.env.user.company_id
        company_currency = company.currency_id

        for viaje in self:
            rate = 0.0
            if viaje.currency_id and viaje.fecha_tasa:
                if viaje.currency_id.id == company_currency.id:
                    # buscar otra moneda distinta a la principal
                    other_currency = self.env['res.currency'].search([
                        ('id', '!=', company_currency.id)
                    ], limit=1)

                    if other_currency:
                        rate_record = self.env['res.currency.rate'].search([
                            ('currency_id', '=', other_currency.id),
                            ('name', '<=', viaje.fecha_tasa)
                        ], order='name desc', limit=1)

                        rate = rate_record.company_rate if rate_record else 0.0
                        _logger.info(
                            f"Viaje en moneda principal ({company_currency.name}), usando tasa de {other_currency.name}: {rate}"
                        )
                else:
                    # si el viaje está en otra moneda, usamos su propia tasa
                    rate_record = self.env['res.currency.rate'].search([
                        ('currency_id', '=', viaje.currency_id.id),
                        ('name', '<=', viaje.fecha_tasa)
                    ], order='name desc', limit=1)

                    rate = rate_record.company_rate if rate_record else 0.0
                    _logger.info(
                        f"Viaje en moneda secundaria ({viaje.currency_id.name}), tasa usada: {rate}"
                    )

            viaje.rate_usd = rate

    @api.onchange('fecha_salida')
    def _onchange_fecha_salida(self):
        if self.fecha_salida:
            self.fecha_tasa = self.fecha_salida.date()



    # En tu modelo gestion.viaje
    """ analytic_tag_ids = fields.Many2many(
        'account.analytic.tag',
        string='Etiquetas Analíticas de Facturas de Cliente',
        compute='_compute_analytic_tag_ids',
        store=False
    )

    @api.depends('freight_invoice_id', 'freight_invoice_id.invoice_line_ids.analytic_tag_ids')
    def _compute_analytic_tag_ids(self):
        for viaje in self:
            tags = self.env['account.analytic.tag']
            # Buscar todas las facturas de cliente relacionadas a este viaje
            facturas = self.env['account.move'].search([
                ('move_type', '=', 'out_invoice'),
                '|',
                ('viaje_relacionado_directo_id', '=', viaje.id),
                ('x_viaje_vinculado', '=', viaje.id),
            ])
            for factura in facturas:
                for linea in factura.invoice_line_ids:
                    tags |= linea.analytic_tag_ids
            viaje.analytic_tag_ids = tags """

    ################################################################################# Fin codigo Tasa  de conversión



    # ==================== CAMPOS BÁSICOS DEL VIAJE ====================
    # Identificación y referencia del viaje
    name = fields.Char(string='Nombre del Viaje', required=True, readonly=True, copy=False, default='Nuevo', tracking=True)
    reference_code = fields.Char(string='Boleto de Viaje', tracking=True)
    
    # Información del cliente y fechas importantes
    cliente_id = fields.Many2one('res.partner', string='Cliente', required=True, tracking=True)
    fecha_creacion = fields.Datetime(string='Fecha de Creación', default=fields.Datetime.now)
    fecha_salida = fields.Datetime(string='Fecha de Salida', tracking=True)
    fecha_llegada = fields.Datetime(string='Fecha de Llegada', tracking=True)
    campo_viaje = fields.Char(string='Campo de Viaje', tracking=True, default='Viaje de Transporte')

    alerta_comida = fields.Datetime(string='Fecha de comida', tracking=True)

    # ==================== ESTADOS DEL VIAJE ====================
    # Control del flujo de trabajo del viaje a través de diferentes estados
    estado_viaje = fields.Selection([
        ('borrador', 'Borrador'),           # Estado inicial del viaje
        ('pendiente', 'Pendiente'),         # Viaje creado, pendiente de asignación
        ('espera_carga', 'En Espera de Carga'),  # Esperando la carga
        ('verificar_combustible', 'Verificar Combustible'),  # Control de combustible
        ('verificar_neumaticos', 'Verificar Neumáticos'),    # Control de neumáticos
        ('ruta_definida', 'Definir Ruta'),  # Ruta establecida
        ('espera_salida', 'Espera de Salida'),  # Listo para salir
        ('en_transito', 'En Tránsito'),     # Viaje en curso
        ('finalizado', 'Finalizado parcialmente'),       # Viaje completado
        ('finalizado_total', 'Cerrado'),  # Viaje completamente finalizado
        ('detenido', 'Detenido'),           # Viaje temporalmente detenido
        ('cancelado', 'Cancelado')          # Viaje cancelado
    ], default='borrador', required=True, tracking=True)

    company_id = fields.Many2one(
        'res.company', 
        string='Compañía', 
        required=True, 
        default=lambda self: self.env.company,
        tracking=True
    )

    # ==================== INFORMACIÓN DEL VEHÍCULO ====================
    # Datos del vehículo asignado al viaje
    vehiculo_id = fields.Many2one('fleet.vehicle', string='Vehículo Asignado', tracking=True)
    placa_vehiculo = fields.Char(string='Placa del Vehículo', related='vehiculo_id.license_plate', readonly=True, tracking=True)
    tipo_vehiculo = fields.Many2one(string='Tipo de Vehículo', related='vehiculo_id.model_id.category_id', tracking=True)
    vehicle_number = fields.Char(string='Nro de Vehiculo', related='vehiculo_id.x_vehicle_number', readonly=True, tracking=True)

    # ==================== INFORMACIÓN DEL CHOFER ====================
    # Datos del chofer asignado al viaje
    #chofer_id = fields.Many2one('hr.employee', string='Chofer Asignado', required=True)
    chofer_id = fields.Many2one('res.partner', string='Chofer Asignado', required=True, tracking=True)
    doc_chofer = fields.Char(string='Cedula Chofer', related='chofer_id.vat', readonly=True, tracking=True)

    # ==================== DESCRIPCIÓN Y COMENTARIOS ====================
    # Campos para información adicional del viaje
    comentarios = fields.Text(string='Comentarios Generales', tracking=True)
    descripcion = fields.Text(string='Descripción del Viaje', tracking=True)

    # ==================== RELACIÓN CON FACTURAS ====================
    # Campos para vincular las diferentes facturas generadas durante el viaje
    invoice_id = fields.Many2one('account.move', string='Invoice', readonly=True, tracking=True)
    freight_invoice_id = fields.Many2one('account.move', string='Factura de Flete', readonly=True, tracking=True)
    incentive_invoice_id = fields.Many2one('account.move', string='Factura de Incentivos', readonly=True, tracking=True)



    # ==================== CONTROL DE FACTURACION DE VIAJES ====================
    estado_facturacion = fields.Selection(
        [
            ('por_facturar', 'Por facturar'),
            ('facturado', 'Facturado')
        ],
        string='Estado de Facturación',
        compute='_compute_estado_facturacion',
        store=True,
    )

    @api.depends('freight_invoice_id', 'invoice_id', 'incentive_invoice_id',
                 'freight_invoice_id.state', 'invoice_id.state', 'incentive_invoice_id.state')
    def _compute_estado_facturacion(self):
        for viaje in self:
            estado = 'por_facturar'
            # Facturas de cliente vinculadas por x_viaje_vinculado
            facturas_vinculadas = self.env['account.move'].search([
                ('move_type', '=', 'out_invoice'),
                ('x_viaje_vinculado', '=', viaje.id),
            ])
            # Solo considerar facturas directas que sean de cliente (out_invoice)
            facturas_directas = []
            for inv in (viaje.freight_invoice_id, viaje.invoice_id, viaje.incentive_invoice_id):
                if inv and getattr(inv, 'move_type', False) == 'out_invoice':
                    facturas_directas.append(inv)
            todas = list(facturas_vinculadas) + facturas_directas
            if any(factura and factura.state in ('draft', 'posted') for factura in todas):
                estado = 'facturado'
            viaje.estado_facturacion = estado

    def action_recalcular_estado_facturacion(self):
        """
        Recalcula el estado de facturación para todos los viajes existentes.
        """
        self.env['gestion.viaje'].search([])._compute_estado_facturacion()
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': '¡Éxito!',
                'message': 'Estados de facturación recalculados correctamente.',
                'type': 'success',
                'sticky': False,
            }
        }

    # =====================================================================================

    

    # ==================== CONFIGURACIÓN DE COMPAÑÍA ====================
    # Campos para la configuración de la compañía y moneda
    company_id = fields.Many2one(
        'res.company', 
        string='Company', 
        required=True, 
        default=lambda self: self.env.company,
        tracking=True
    )

    currency_id = fields.Many2one(
        'res.currency', 
        string='Currency', 
        required=True, 
        default=lambda self: self.env.company.currency_id,
        tracking=True
    )

    # ==================== RELACIONES CON OTROS MODELOS ====================
    # Líneas de gastos asociadas al viaje
    expense_line_ids = fields.One2many(
        'travel.expense.line', 
        'travel_id', 
        string='Expense Lines',
        tracking=True
    )

    #Linea de descuento de incentivos choferes
    discount_incentive_line_ids = fields.One2many(
        'driver.discount.line', 
        'travel_id',
        string='Línea de Descuento de Incentivos Choferes',
        tracking=True
    )

    # lineas de productos de viaje
    product_line_ids = fields.One2many(
        'travel.product.line', 
        'travel_id', 
        string='Travel Product Lines',
        tracking=True
    )

    # lineas de productos de viaje
    cobretag_line_ids = fields.One2many(
        'register.cobretag', 
        'travel_id', 
        string='Línea de Cobretag',
        tracking=True
    )

    # Sumatoria de subtotales de gastos
    expense_total = fields.Float(
        string='Gastos del Viaje',
        digits=(16, 4),
        compute='_compute_expense_total',
        tracking=True,
        store=True
    )


    @api.depends('expense_line_ids.price_subtotal')
    def _compute_expense_total(self):
        """
        Calcula la sumatoria de los subtotales de todas las líneas de gasto.
        
        Este método:
        1. Se ejecuta automáticamente cuando cambian los subtotales de las líneas de gasto
        2. Suma todos los subtotales de las líneas de gasto
        3. Almacena el resultado en el campo expense_total
        """
        for record in self:
            record.expense_total = sum(record.expense_line_ids.mapped('price_subtotal'))

    # Sumatoria de precio unitario de descuentos de incentivos choferes
    discount_incentive_total = fields.Float(
        string='Descuentos de Incentivos Choferes',
        digits=(16, 4),
        compute='_compute_discount_incentive_total',
        tracking=True,
        store=True
    )

    @api.depends('discount_incentive_line_ids.price_unit')
    def _compute_discount_incentive_total(self):
        """
        Calcula la sumatoria de los precios unitarios de todas las líneas de descuento de incentivos choferes.
        
        Este método:
        1. Se ejecuta automáticamente cuando cambian los precios unitarios de las líneas de descuento
        2. Suma todos los precios unitarios de las líneas de descuento
        3. Almacena el resultado en el campo discount_incentive_total
        """
        for record in self:
            record.discount_incentive_total = sum(record.discount_incentive_line_ids.mapped('price_unit'))

    #############################################################################################################

    # Destinos programados para el viaje
    destination_line_ids = fields.One2many(
        'destination.line', 
        'travel_id', 
        string='Destinos',
        tracking=True
    )

    # Sumatoria de totales de destinos
    destination_total = fields.Float(
        string='Precio de Viaje',
        digits=(16, 4),
        compute='_compute_destination_total',
        tracking=True,
        store=True
    )


    peso_total_destino = fields.Float(
        string='Peso Total Destino',
        digits=(16, 4),
        compute='_compute_destination_total',
        tracking=True,
        store=True
    )

    @api.depends('destination_line_ids.total_price')
    def _compute_destination_total(self):
        """
        Calcula la sumatoria de los totales de todas las líneas de destino.
        
        Este método:
        1. Se ejecuta automáticamente cuando cambian los totales de las líneas de destino
        2. Suma todos los totales de las líneas de destino
        3. Almacena el resultado en el campo destination_total
        """
        for record in self:
            record.destination_total = sum(record.destination_line_ids.mapped('total_price'))
            record.peso_total_destino = sum(record.destination_line_ids.mapped('weight_destination'))

    # Incentivos aplicables al viaje
    incentive_line_ids = fields.One2many(
        'travel.incentive.line', 
        'travel_id', 
        string='Incentivos',
        tracking=True
    )


    # Sumatoria de incentivos ganados
    incentive_total = fields.Float(
        string='Incentivos Chofer',
        digits=(16, 4),
        compute='_compute_incentive_total',
        tracking=True,
        store=True
    )

    # Metodo para calcular la sumatoria de incentivos ganados
    @api.depends('incentive_line_ids.incentive_earned')
    def _compute_incentive_total(self):
        """
        Calcula la sumatoria de los incentivos ganados.
        
        Este método:
        1. Se ejecuta automáticamente cuando cambian los incentivos ganados
        2. Suma todos los incentivos ganados basados en los kilómetros recorridos
        3. Almacena el resultado en el campo incentive_total
        """
        for record in self:
            record.incentive_total = sum(record.incentive_line_ids.mapped('incentive_earned'))



    #Sumatoria de totales de productos
    product_total = fields.Float(
        string='Caleta de Productos',
        digits=(16, 4),
        compute='_compute_product_total',
        tracking=True,
        store=True
    )

    cobretag_total = fields.Float(
        string='Total Cobretag',
        digits=(16, 4),
        compute='_compute_cobretag_total',
        tracking=True,
        store=True
    )

    cantidad_total = fields.Float(
        string='Total Cobretag',
        digits=(16, 4),
        compute='_compute_cobretag_total',
        tracking=True,
        store=True
    )

    # Metodo para calcular la sumatoria de subtotales de productos
    @api.depends('product_line_ids.price_subtotal')
    def _compute_product_total(self):
        """
        Calcula la sumatoria de los subtotales de todas las líneas de productos.
        
        Este método:
        1. Se ejecuta automáticamente cuando cambian los subtotales de las líneas de productos
        2. Suma todos los subtotales de las líneas de productos
        3. Almacena el resultado en el campo product_total
        """
        for record in self:
            record.product_total = sum(record.product_line_ids.mapped('price_subtotal'))


    # Metodo para calcular la sumatoria de subtotales de cobretag
    @api.depends('cobretag_line_ids.price_subtotal')
    def _compute_cobretag_total(self):
        """
        Calcula la sumatoria de los subtotales de todas las líneas de cobretag.
        
        Este método:
        1. Se ejecuta automáticamente cuando cambian los subtotales de las líneas de cobretag
        2. Suma todos los subtotales de las líneas de cobretag
        3. Almacena el resultado en el campo cobretag_total
        """
        for record in self:
            record.cobretag_total = sum(record.cobretag_line_ids.mapped('price_subtotal'))
            record.cantidad_total = sum(record.cobretag_line_ids.mapped('product_qty'))


     # sumatoria del campo weight en las lineas de productos
    total_weight = fields.Float(
        string='Peso Total de Productos',
        compute='_compute_total_weight',
        tracking=True,
        store=True,
        digits=(16, 4)
    )
    @api.depends('product_line_ids.weight')
    def _compute_total_weight(self):
        """
        Calcula la sumatoria del peso total de los productos.
        
        Este método:
        1. Se ejecuta automáticamente cuando cambian los pesos de las líneas de productos
        2. Suma todos los pesos de las líneas de productos
        3. Almacena el resultado en el campo total_weight
        """
        for record in self:
            record.total_weight = sum(record.product_line_ids.mapped('weight'))



    #campo computado para calcular la utiliadad del viaje
    travel_utility = fields.Float(
        string='Utilidad del Viaje',
        compute='_compute_utilidad_viaje',
        tracking=True,
        store=True,
        digits=(16, 4)
    )


    #######################################################
    # Campos en Bs

    destination_total_bs = fields.Float(
        string='Precio de Viaje (Bs)',
        digits=(16, 4),
        compute='_compute_total_bs',
        tracking=True,
        store=True
    )

    expense_total_bs = fields.Float(
        string='Total gastos (Bs)',
        digits=(16, 4),
        compute='_compute_total_bs',
        tracking=True,
        store=True
    )

    product_total_bs = fields.Float(
        string='Total Caleta (Bs)',
        digits=(16, 4),
        compute='_compute_total_bs',
        tracking=True,
        store=True
    )

    incentive_total_bs = fields.Float(
        string='Total Incentivo (Bs)',
        digits=(16, 4),
        compute='_compute_total_bs',
        tracking=True,
        store=True
    )

    costo_combustible_bs = fields.Float(
        string='Costo de Combustible(Bs)',
        digits=(16, 4),
        compute='_compute_total_bs',
        tracking=True,
        store=True
    )

    travel_utility_bs = fields.Float(
        string='Total Utilidad (Bs)',
        digits=(16, 4),
        compute='_compute_total_bs',
        tracking=True,
        store=True
    )

    @api.depends('destination_total', 'rate_usd', 'expense_total', 'product_total', 'incentive_total', 'x_studio_costo_combustible_', 'travel_utility')
    def _compute_total_bs(self):
        """
        Convierte el total del destino a la moneda local (Bs) usando la tasa de conversión.
        
        Este método:
        1. Se ejecuta automáticamente cuando cambian el total del destino o la tasa de conversión
        2. Multiplica el total del destino por la tasa de conversión
        3. Almacena el resultado en el campo destination_total_bs
        """
        for record in self:
            if record.rate_usd and record.destination_total:
                record.destination_total_bs = record.destination_total * record.rate_usd
            else:
                record.destination_total_bs = 0.0

            if record.rate_usd and record.expense_total:
                record.expense_total_bs = record.expense_total * record.rate_usd
            else:
                record.expense_total_bs = 0.0

            if record.rate_usd and record.product_total:
                record.product_total_bs = record.product_total * record.rate_usd
            else:
                record.product_total_bs = 0.0

            if record.rate_usd and record.incentive_total:
                record.incentive_total_bs = record.incentive_total * record.rate_usd
            else:
                record.incentive_total_bs = 0.0

            if record.rate_usd and record.x_studio_costo_combustible_:
                record.costo_combustible_bs = record.x_studio_costo_combustible_ * record.rate_usd
            else:
                record.costo_combustible_bs = 0.0

            if record.rate_usd and record.travel_utility:
                record.travel_utility_bs = record.travel_utility * record.rate_usd
            else:
                record.travel_utility_bs = 0.0


        # tu botón para recalcular todos los registros
    def action_recalcular_totales(self):
        """
        Recalcula los totales en Bs para todos los registros de gestion.viaje
        """
        viajes = self.env['gestion.viaje'].search([])
        for viaje in viajes:
            viaje._compute_total_bs()

    
    #######################################################

    # Método para calcular la utilidad del viaje
    @api.depends('expense_total', 'destination_total', 'incentive_total', 'product_total', 'total_fuel_cost', 'discount_incentive_total', 'cobretag_total')
    def _compute_utilidad_viaje(self):
        """
        Calcula la utilidad del viaje restando los gastos totales de los ingresos totales.
        
        Este método:
        1. Se ejecuta automáticamente cuando cambian los totales de gastos, destinos o incentivos
        2. Calcula la utilidad como: ingresos (destinos + incentivos) - gastos
        3. Almacena el resultado en el campo travel_utility
        """
        for record in self:
            ingresos_totales = (record.destination_total - record.product_total)
            record.travel_utility = ingresos_totales - (record.expense_total + record.incentive_total + record.x_studio_costo_combustible_ + record.discount_incentive_total + record.cobretag_total)


    # metodo para recalcular la utilidad del viaje
    def action_recalculate_utility(self):
        """
        Recalcula la utilidad del viaje.
        
        Este método:
        1. Llama al método _compute_utilidad_viaje para actualizar el campo travel_utility
        2. Recarga la vista actual para reflejar los cambios
        """
        self.ensure_one()
        self._compute_utilidad_viaje()
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }
    


    # ==================== CONTROL DE COMBUSTIBLE ====================
    # Registro y control del consumo de combustible
    fuel_control_name = fields.Many2one(
        'fuel.control',
        string='Nombre del Combustible',
        tracking=True
    )

    fuel_control_ids = fields.One2many(
        'fuel.control', 
        'travel_name_id', 
        string='Fuel Controls',
        tracking=True
    )

    # ==================== UBICACIÓN DE PARTIDA ====================
    # Punto de inicio del viaje y sus coordenadas
    partida_id = fields.Many2one(
        'gestion.ubicacion', 
        string='Punto de Partida', 
        domain=[('type_location', '=', 'ubicacion_partida')],
        required=True,
        tracking=True
    )

    journal_id = fields.Many2one(
    'account.journal',
    string='Diario',
    domain=[('code', '=', 'NEPT')],  # Por ejemplo, si el código del diario es BNK1
    required=True,
    default=lambda self: self.env['account.journal'].search([('code', '=', 'NEPT')], limit=1).id,
    tracking=True
    )
    partida_latitud = fields.Float(
        string='Latitud del Punto de Partida', 
        related='partida_id.latitude', 
        readonly=True,
        tracking=True
    )
    partida_longitud = fields.Float(
        string='Longitud del Punto de Partida', 
        related='partida_id.longitude', 
        readonly=True,
        tracking=True
    )

    





    # ==================== CHECKLIST DE CONTROL ====================
    # Verificaciones necesarias antes de iniciar el viaje
    checklist_complete_load = fields.Boolean(string='Carga Completa', tracking=True)
    checklist_optimal_vehicle_condition = fields.Boolean(string='Condición Óptima del Vehículo', tracking=True)
    checklist_fuel_verified = fields.Boolean(string='Combustible Verificado', tracking=True)
    checklist_route_assigned = fields.Boolean(string='Ruta Asignada', tracking=True)
    checklist_approved_perdiem = fields.Boolean(string='Viáticos Aprobados', tracking=True)
    checklist_tire_condition = fields.Boolean(string='Condición de los Neumáticos', tracking=True)

    # ==================== CONTROL DE VEHÍCULO ====================
    # Registro de kilometraje y consumo de combustible
    """ start_km = fields.Float(string='Kilómetros Iniciales', related='fuel_control_name.start_km', readonly=True)
    end_km = fields.Float(string='Kilómetros Finales', related='fuel_control_name.end_km', readonly=True)
    fuel_start_liters = fields.Float(string='Litros Iniciales', related='fuel_control_name.fuel_start_liters', readonly=True)
    fuel_end_liters = fields.Float(string='Litros Finales', related='fuel_control_name.fuel_end_liters', readonly=True)
    fuel_load = fields.Float(string='Carga de Combustible', related='fuel_control_name.fuel_load', readonly=True)
    description_fuel_load = fields.Text(string='Descripción de la Carga de Combustible', related='fuel_control_name.description_fuel_load', readonly=True)
    fuel_consumption = fields.Float(string='Consumo de Combustible', related='fuel_control_name.fuel_consumption', readonly=True)
    distance_traveled = fields.Float(string='Kilómetros Recorridos', related='fuel_control_name.distance_traveled', readonly=True)
    price_per_liter = fields.Float(string='Precio por Litro', related='fuel_control_name.price_per_liter', readonly=True)
    total_fuel_cost = fields.Float(string='Costo Total del Combustible', related='fuel_control_name.total_fuel_cost', readonly=True) """




    #start_km = fields.Float(string='Kilómetros Iniciales')
    end_km = fields.Float(string='Kilómetros Finales')
    #fuel_start_liters = fields.Float(string='Litros Iniciales')
    #fuel_end_liters = fields.Float(string='Litros Finales')
    fuel_load = fields.Float(string='Carga de Combustible')
    price_per_liter = fields.Float(string='Precio por Litro', default=0.70)
    nro_vehiculo = fields.Char(string='Número del Vehículo')
    chofer = fields.Char(string='Chofer')
    fecha_salida = fields.Datetime(string='Fecha de Salida')
    fecha_llegada = fields.Datetime(string='Fecha de Llegada', tracking=True)
    destino_viaje = fields.Char(string='Destino del Viaje')
    description_fuel_load = fields.Text(string='Descripción de la Carga de Combustible')

    #Probar si funciona con el campo relacionado al registro del vehiculo
    rendimiento_km_litro = fields.Float(string='Rendimiento (km/litro)', readonly=False, tracking=True)
    """ rendimiento_km_litro = fields.Float(string='Rendimiento (km/litro)', related='vehiculo_id.fuel_efficiency', readonly=False, tracking=True) """

    @api.onchange('vehiculo_id')
    def _onchange_vehiculo_id(self):
        if self.vehiculo_id and self.vehiculo_id.fuel_efficiency:
            self.rendimiento_km_litro = self.vehiculo_id.fuel_efficiency
        else:
            self.rendimiento_km_litro = 0.0



    ticket_id = fields.Many2one(
        'ticket.recarga', 
        string='ID del Ticket',
        tracking=True
    )

    fuel_consumption = fields.Float(string='Consumo de Combustible', related='fuel_control_name.fuel_consumption', readonly=True)
    distance_traveled = fields.Float(string='Kilómetros Recorridos', related='fuel_control_name.distance_traveled', readonly=True)
    total_fuel_cost = fields.Float(string='Costo Total del Combustible', related='fuel_control_name.total_fuel_cost', readonly=True)
    litros_estimados = fields.Float(string='Litros Estimados', related='fuel_control_name.litros_estimados', readonly=True)

    """ fuel_start_liters = fields.Float(string='Litros Iniciales', readonly=True)
    fuel_end_liters = fields.Float(string='Litros Finales', readonly=True)
    start_km = fields.Float(string='Kilómetros Iniciales', readonly=True)
    end_km = fields.Float(string='Kilómetros Finales', readonly=True) """

    if not ticket_id:
        fuel_start_liters = fields.Float(string='Litros Iniciales', related='fuel_control_name.fuel_start_liters', readonly=True)
        fuel_end_liters = fields.Float(string='Litros Finales', related='fuel_control_name.fuel_end_liters', readonly=True)
        start_km = fields.Float(string='Kilómetros Iniciales', related='fuel_control_name.start_km', readonly=True)
        end_km = fields.Float(string='Kilómetros Finales', related='fuel_control_name.end_km', readonly=True)
    else:
        fuel_start_liters = fields.Float(string='Litros Iniciales')
        fuel_end_liters = fields.Float(string='Litros Finales')
        start_km = fields.Float(string='Kilómetros Iniciales')
        end_km = fields.Float(string='Kilómetros Finales')

    @api.onchange('ticket_id')
    def _onchange_ticket_id(self):
        if self.ticket_id:
            self.start_km = self.ticket_id.kilometros
            self.fuel_start_liters = self.ticket_id.total_litros

    def action_create_fuel_control(self):
        """Crea o actualiza un registro en fuel.control asociado a este viaje y abre su formulario"""
        self.ensure_one()  # asegura que se ejecute sobre un solo viaje

        values = {
            'travel_name_id': self.id,
            'vehicle_plate': self.placa_vehiculo,
            'vehicle_number': self.vehicle_number,
            'name': self.name,
            'nro_vehiculo': self.vehicle_number,
            'chofer': self.chofer_id.name if self.chofer_id else False,
            'fecha_salida': self.fecha_salida,
            'fecha_llegada': self.fecha_llegada,
            'destino_viaje': ', '.join(self.destination_line_ids.mapped('name')) if self.destination_line_ids else '',
            'start_km': self.start_km,
            'end_km': self.end_km,
            'rendimiento_km_litro': self.rendimiento_km_litro,
            'fuel_start_liters': self.fuel_start_liters,
            'fuel_end_liters': self.fuel_end_liters,
            'fuel_load': self.fuel_load,
            'price_per_liter': self.price_per_liter,
            'description_fuel_load': self.description_fuel_load,
        }

        if self.fuel_control_name:  
            # 🔹 Ya existe → actualizar
            self.fuel_control_name.write(values)
            fuel_control = self.fuel_control_name
        else:
            # 🔹 No existe → crear
            fuel_control = self.env['fuel.control'].create(values)
            self.fuel_control_name = fuel_control.id

        return {
            'type': 'ir.actions.act_window',
            'name': 'Control de Combustible',
            'res_model': 'fuel.control',
            'view_mode': 'form',
            'res_id': fuel_control.id,
            'target': 'current',
        }



    # ==================== MÉTODOS DE CONTROL DE ESTADO ====================
    @api.onchange(
        'checklist_complete_load',
        'checklist_optimal_vehicle_condition',
        'checklist_fuel_verified',
        'checklist_route_assigned',
        'checklist_driver_assigned',
        'checklist_approved_perdiem',
        'checklist_tire_condition'
    )
    def _onchange_checklist(self):
        """
        Actualiza el estado del viaje cuando se completan todas las verificaciones del checklist.
        
        Este método se ejecuta automáticamente cuando se modifica cualquier campo del checklist.
        Si todos los campos están marcados como completados, el estado del viaje cambia a 'espera_salida'.
        """
        for record in self:
            if (
                record.checklist_complete_load and
                record.checklist_optimal_vehicle_condition and
                record.checklist_fuel_verified and
                record.checklist_route_assigned and
                record.checklist_driver_assigned and
                record.checklist_approved_perdiem and
                record.checklist_tire_condition
            ):
                record.estado_viaje = 'espera_salida'

    # ==================== MÉTODOS DE CONTROL DE COMBUSTIBLE ====================
    def action_open_fuel_control_form(self):
        """
        Abre el formulario de control de combustible con los datos del viaje.
        
        Este método:
        1. Marca el checklist de combustible como verificado
        2. Cambia el estado del viaje a 'verificar_neumaticos'
        3. Abre el formulario de control de combustible con los datos del vehículo
        """
        self.ensure_one()
        self.checklist_fuel_verified = True
        self.estado_viaje = 'ruta_definida'

        """ return {
            'type': 'ir.actions.act_window',
            'name': 'Control de Combustible',
            'res_model': 'fuel.control',
            'view_mode': 'form',
            'view_id': self.env.ref('travels_management.view_fuel_start_form').id,
            'target': 'current',
            'context': {
                'default_vehicle_plate': self.placa_vehiculo,
                'default_vehicle_number': self.vehicle_number,
                'default_travel_name': self.name,
                'default_name': self.name,
            },
        } """
    
    #campos no editables del formulario al estar el viaje en estado cerrado
    close_travel = fields.Boolean(compute='_compute_editable')

    @api.depends('estado_viaje')
    def _compute_editable(self):
        """
        Determina si el viaje está cerrado y no se pueden editar los campos.
        
        Este método verifica el estado del viaje y establece el campo close_travel
        como True si el viaje está en estado 'finalizado_total'.
        """
        for record in self:
            record.close_travel = record.estado_viaje == 'finalizado_total'


    #verifica si el viaje esta en estado de finalizado_total y lo vuelve a finalizado
    def action_open_travel(self):
        for record in self:
            if record.estado_viaje == 'finalizado_total':
                self.estado_viaje = 'finalizado'
        

    #muestra el boton de combustible de llegada
    fuel_check = fields.Boolean(string='Combustible Verificado', default=False)
    show_buttom = fields.Boolean(compute='_compute_show_buttom')

    @api.depends('estado_viaje', 'fuel_check')
    def _compute_show_buttom(self):
        """
        Determina si se debe mostrar el botón de control de combustible.
        
        Este método verifica el estado del viaje y si el combustible ha sido verificado.
        El botón se mostrará solo si el viaje está en estado 'verificar_combustible' o 'en_transito'
        y el combustible ha sido verificado.
        """
        for record in self:
            record.show_buttom = record.estado_viaje == 'finalizado' and not record.fuel_check

    #abre el registro de control de combustible existente para el viaje para registrar el consumo de combustible en la llegada
    def action_open_fuel_control(self):
        """
        Abre el registro de control de combustible existente para el viaje.
        
        Este método busca el registro de control de combustible asociado al viaje
        y lo abre en modo formulario. Si no existe, recarga la página.
        """
        self.ensure_one()
        self.fuel_check = True
        """ fuel_control = self.env['fuel.control'].search([('travel_name', '=', self.name)], limit=1)
        if (fuel_control):
            return {
                'type': 'ir.actions.act_window',
                'name': 'Control de Combustible',
                'res_model': 'fuel.control',
                'view_mode': 'form',
                'res_id': fuel_control.id,
                'target': 'current',
            }
        else:
            return {
                'type': 'ir.actions.client',
                'tag': 'reload',
            } """

    # ==================== MÉTODOS DE CONTROL DE ESTADO DEL VIAJE ====================
    def action_confirm_exit(self):
        """
        Confirma la salida del viaje.
        
        Este método:
        1. Registra la fecha y hora de salida
        2. Cambia el estado del viaje a 'en_transito'
        """
        self.ensure_one()
        self.fecha_salida = fields.Datetime.now()
        self.estado_viaje = 'en_transito'
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }

    def action_confirm_exit_table(self):
        """
        Confirma la salida del viaje.
        
        Este método:
        1. Registra la fecha y hora de salida
        2. Cambia el estado del viaje a 'en_transito'
        """
        self.ensure_one()
        self.fecha_salida = fields.Datetime.now()
        return {
            'name': 'Registrar llegada de vehículo',
            'type': 'ir.actions.act_window',
            'res_model': 'viaje.flotilla.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_vehiculo_id': self.vehiculo_id.id if hasattr(self, 'vehiculo_id') else False,
                'default_viaje_id': self.id,
                'default_destino': self.farthest_destination.name or '',
                'default_chofer': self.chofer_id.name or '',
            }
        }
    

    def action_confirm_arrival(self):
        """
        Confirma la llegada del viaje.
        
        Este método:
        1. Registra la fecha y hora de llegada
        2. Cambia el estado del viaje a 'finalizado'
        """
        self.ensure_one()
        self.fecha_llegada = fields.Datetime.now()
        self.estado_viaje = 'finalizado'
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }


    
    def action_confirm_arrival_table(self):
        """
        Confirma la llegada del viaje y abre el wizard de registro.
        """
        self.ensure_one()
        self.fecha_llegada = fields.Datetime.now()
        return {
            'name': 'Registrar llegada de vehículo',
            'type': 'ir.actions.act_window',
            'res_model': 'viaje.flotilla.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_vehiculo_id': self.vehiculo_id.id if hasattr(self, 'vehiculo_id') else False,
                'default_viaje_id': self.id,
                'default_destino': self.farthest_destination.name or '',
                'default_chofer': self.chofer_id.name or '',
            }
        }


    
        # Al precionar el boton action_close_travel se el estado del viaje cambia a cerrado 
    def action_close_travel(self):
        """
        Cierra el viaje.
        
        Este método:
        1. Cambia el estado del viaje a 'finalizado_total'
        2. Marca todos los campos como no editables
        """
        self.ensure_one()
        self.estado_viaje = 'finalizado_total'
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }
    

    #Retrocede el estado del viaje a 'en_transito' y permite editar la fecha de llegada
    def action_return_transit(self):
        """
        Confirma la llegada del viaje.
        
        Este método:
        1. Registra la fecha y hora de llegada
        2. Cambia el estado del viaje a 'finalizado'
        """
        self.ensure_one()
        self.fecha_llegada = False
        self.estado_viaje = 'en_transito'
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }

    #Cancela el viaje y cambia el estado a 'cancelado'
    def action_cancel(self):
        """
        Cancela el viaje.
        
        Este método cambia el estado del viaje a 'cancelado'.
        """
        self.ensure_one()
        self.estado_viaje = 'cancelado'
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }
    #asignación de la carga completa y cambia el estado del viaje a 'verificar_combustible'
    def action_assign_load(self):
        """
        Marca la carga como asignada.
        
        Este método:
        1. Marca el checklist de carga como completado
        2. Cambia el estado del viaje a 'verificar_combustible'
        """
        self.ensure_one()
        self.estado_viaje = 'verificar_combustible'
        self.checklist_complete_load = True
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }
    
    #Estado de los neumaticos verificado y cambia el estado del viaje a 'ruta_definida'
    def action_verify_tires(self):
        """
        Verifica el estado de los neumáticos.
        
        Este método:
        1. Marca el checklist de neumáticos como completado
        2. Cambia el estado del viaje a 'ruta_definida'
        """
        self.ensure_one()
        self.estado_viaje = 'ruta_definida'
        self.checklist_tire_condition = True
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }
    
    #ruta ya definida y cambia el estado del viaje a 'espera_salida'
    def action_define_route(self):
        """
        Define la ruta del viaje.
        
        Este método:
        1. Verifica que existan destinos asignados
        2. Marca el checklist de ruta como completado
        3. Marca el checklist de condición del vehículo como completado
        4. Cambia el estado del viaje a 'espera_salida'
        
        Raises:
            UserError: Si no hay destinos asignados al viaje
        """
        self.ensure_one()
        
        if not self.destination_line_ids:
            raise UserError('No hay líneas de destino agregadas. Por favor, agregue al menos una línea de destino para continuar.')
        
        self.estado_viaje = 'espera_salida'
        self.checklist_route_assigned = True
        self.checklist_optimal_vehicle_condition = True
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }
    
    #confirma la salida del viaje y cambia el estado a 'en_transito'
    def action_start_trip(self):
        """
        Inicia el viaje.
        
        Este método cambia el estado del viaje a 'en_transito'.
        """
        self.ensure_one()
        self.estado_viaje = 'en_transito'
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }

    #detiene temporalmente el viaje y cambia el estado a 'detenido'
    def action_stop_trip(self):
        """
        Detiene temporalmente el viaje.
        
        Este método cambia el estado del viaje a 'detenido'.
        """
        self.ensure_one()
        self.estado_viaje = 'detenido'
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }
    
    #viaticos aprobados y cambia el estado del viaje a 'espera_carga'
    def action_approve_expenses(self):
        """
        Aprueba los gastos del viaje.
        
        Este método:
        1. Verifica que existan líneas de gasto
        2. Marca el checklist de viáticos como aprobado
        3. Cambia el estado del viaje a 'espera_carga'
        
        Raises:
            UserError: Si no hay líneas de gasto agregadas
        """
        self.ensure_one()
        
        if not self.expense_line_ids:
            raise UserError('No hay líneas de gastos agregadas. Por favor, agregue al menos una línea de gasto para continuar.')
        
        self.estado_viaje = 'espera_carga'
        self.checklist_approved_perdiem = True
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }
    
    # ==================== MÉTODOS DE FACTURACIÓN DE PRODUCTOS CALETA DE VIAJE ====================
    can_invoice_products = fields.Boolean(
        string='Puede Facturar Productos',
        compute='_compute_can_invoice_products',
        store=True, 
        tracking=True
    )
    @api.depends('product_line_ids', 'invoice_id')
    def _compute_can_invoice_products(self):
        """
        Determina si se pueden facturar los productos del viaje.
        
        Este método verifica si existen líneas de productos que no han sido facturadas.
        El botón de facturación se mostrará solo si hay productos pendientes de facturar.
        """
        for record in self:
            record.can_invoice_products = bool(
                record.product_line_ids.filtered(lambda line: not line.invoiced)
            )
    def action_invoice_products(self):
        """
        Genera una factura para los productos del viaje.
        
        Este método:
        1. Verifica que existan líneas de productos
        2. Filtra las líneas no facturadas
        3. Crea una factura con las líneas de productos
        4. Marca las líneas como facturadas
        5. Relaciona la factura con el viaje
        
        Raises:
            UserError: Si no hay líneas de productos o si no hay productos para facturar
        """
        self.ensure_one()

        if not self.product_line_ids:
            raise UserError('No hay líneas de productos agregadas.')
        
        lines_to_invoice = self.product_line_ids.filtered(lambda line: not line.invoiced)
        if not lines_to_invoice:
            raise UserError('No hay líneas de productos para facturar.')
        
        invoice_lines = []
        for line in lines_to_invoice:
            invoice_lines.append((0, 0, {
                'product_id': line.product_id.id,
                'name': line.name,
                'quantity': 1,
                'account_id': line.account_id.id,
                'price_unit': line.price_subtotal,
                'price_subtotal': line.price_subtotal,
            }))

        viaje_record = self.env['gestion.viaje'].search([('name', '=', self.name)], limit=1)
        if not viaje_record:
            raise UserError('No se encontró un viaje con ese código')

        invoice = self.env['account.move'].create({
            'move_type': 'in_invoice',
            'partner_id': self.chofer_id.id,
            'invoice_date': fields.Date.today(),
            'currency_id': self.currency_id.id,
            'invoice_line_ids': invoice_lines,
            'x_viaje_vinculado': viaje_record.id,
            'journal_id': self.journal_id.id,
        })

        lines_to_invoice.invoiced = True
        self.invoice_id = invoice.id

        ###############################################################################################
        #si el viaje esta en estado finalizado parcial o cerrado
        #verifica si hay lineas de gasto, destinos, incentivos o productos que no se haya facturado
        if self.estado_viaje in ['finalizado', 'finalizado_total']:
            if (self.expense_line_ids.filtered(lambda line: not line.invoiced) or
                self.destination_line_ids.filtered(lambda d: d.billable and not d.invoiced) or
                self.incentive_line_ids.filtered(lambda line: not line.invoiced) or
                self.product_line_ids.filtered(lambda line: not line.invoiced)):
                self.estado_viaje = 'finalizado'
        ###############################################################################################

        return {
            'type': 'ir.actions.act_window',
            'name': 'Factura',
            'res_model': 'account.move',
            'view_mode': 'form',
            'res_id': invoice.id,
            'target': 'current',
        }
    

    # ==================== MÉTODOS DE FACTURACIÓN GASTOS ====================
    can_invoice_expenses = fields.Boolean(
        string='Puede Facturar Gastos',
        compute='_compute_can_invoice_expenses',
        store=True, 
        tracking=True
    )

    @api.depends('expense_line_ids', 'invoice_id')
    def _compute_can_invoice_expenses(self):
        """
        Determina si se pueden facturar los gastos del viaje.
        
        Este método verifica si existen líneas de gasto que no han sido facturadas.
        El botón de facturación se mostrará solo si hay gastos pendientes de facturar.
        """
        for record in self:
            record.can_invoice_expenses = bool(
                record.expense_line_ids.filtered(lambda line: not line.invoiced)
            )

    def action_invoice_expenses(self):
        """
        Genera una factura para los gastos del viaje.
        
        Este método:
        1. Verifica que existan líneas de gasto
        2. Filtra las líneas no facturadas
        3. Crea una factura con las líneas de gasto
        4. Marca las líneas como facturadas
        5. Relaciona la factura con el viaje
        
        Raises:
            UserError: Si no hay líneas de gasto o si no hay gastos para facturar
        """
        self.ensure_one()

        if not self.expense_line_ids:
            raise UserError('No hay líneas de gasto agregadas.')
        
        lines_to_invoice = self.expense_line_ids.filtered(lambda line: not line.invoiced)
        if not lines_to_invoice:
            raise UserError('No hay líneas de gasto para facturar.')
        
        invoice_lines = []
        for line in lines_to_invoice:
            invoice_lines.append((0, 0, {
                'product_id': line.product_id.id,
                'name': line.name,
                'quantity': line.product_qty,
                'account_id': line.account_id.id,
                'price_unit': line.price_unit,
                'price_subtotal': line.price_subtotal,
            }))

        viaje_record = self.env['gestion.viaje'].search([('name', '=', self.name)], limit=1)
        if not viaje_record:
            raise UserError('No se encontró un viaje con ese código')

        invoice = self.env['account.move'].create({
            'move_type': 'in_invoice',
            'partner_id': self.chofer_id.id,
            'invoice_date': fields.Date.today(),
            'currency_id': self.currency_id.id,
            'invoice_line_ids': invoice_lines,
            'x_viaje_vinculado': viaje_record.id,
            'journal_id': self.journal_id.id,
        })

        lines_to_invoice.invoiced = True
        self.invoice_id = invoice.id

        ###############################################################################################
        #si el viaje esta en estado finalizado parcial o cerrado
        #verifica si hay lineas de gasto, destinos, incentivos o productos que no se haya facturado
        if self.estado_viaje in ['finalizado', 'finalizado_total']:
            if (self.expense_line_ids.filtered(lambda line: not line.invoiced) or
                self.destination_line_ids.filtered(lambda d: d.billable and not d.invoiced) or
                self.incentive_line_ids.filtered(lambda line: not line.invoiced) or
                self.product_line_ids.filtered(lambda line: not line.invoiced)):
                self.estado_viaje = 'finalizado'
        ###############################################################################################

        return {
            'type': 'ir.actions.act_window',
            'name': 'Factura',
            'res_model': 'account.move',
            'view_mode': 'form',
            'res_id': invoice.id,
            'target': 'current',
        }

    # ==================== CONTROL DE DESTINOS ====================
    farthest_destination = fields.Many2one(
        'destination.line', 
        string='Destino Más Lejano', 
        compute='_compute_farthest_destination', 
        store=True, 
        tracking=True
    )

    city = fields.Char(string='Ciudad', related='farthest_destination.city', store=True, readonly=True)
    state = fields.Char(string='Estado', related='farthest_destination.state', store=True, readonly=True)
    country = fields.Char(string='Pais', related='farthest_destination.country', store=True, readonly=True)
    km_distance = fields.Float(string='Distancia (Km)', related='farthest_destination.km_distance', store=True, readonly=True)
    distance = fields.Float(string='Distancia (Km)', related='farthest_destination.distance_from_start', store=True, readonly=True)

    @api.depends('destination_line_ids.distance_from_start')
    def _compute_farthest_destination(self):
        """
        Calcula el destino más lejano del punto de partida.
        
        Este método:
        1. Verifica si hay destinos asignados
        2. Encuentra el destino con la mayor distancia desde el punto de partida
        3. Actualiza los campos relacionados con el destino más lejano
        """
        for record in self:
            if record.destination_line_ids:
                farthest = max(record.destination_line_ids, key=lambda line: line.distance_from_start or 0.0)
                record.farthest_destination = farthest
            else:
                record.farthest_destination = False

    # ==================== CONTROL DE DESTINOS CON MAYOR DISTANCIA EN KM ====================
    farthest_km_destination = fields.Many2one(
        'destination.line',
        string='Destino con Mayor Km',
        compute='_compute_farthest_km_destination',
        store=True,
        tracking=True
    )

    # Campos relacionados con el destino más lejano en kilómetros
    city_km = fields.Char(string='Ciudad (Km)', related='farthest_km_destination.city', store=True, readonly=True)
    state_km = fields.Char(string='Estado (Km)', related='farthest_km_destination.state', store=True, readonly=True)
    country_km = fields.Char(string='Pais (Km)', related='farthest_km_destination.country', store=True, readonly=True)
    km_distance_max = fields.Float(string='Distancia Máxima (Km)', related='farthest_km_destination.km_distance', store=True, readonly=True)

    @api.depends('destination_line_ids.km_distance')
    def _compute_farthest_km_destination(self):
        """
        Trae la línea de destino con el mayor valor en km_distance.
        """
        for record in self:
            if record.destination_line_ids:
                farthest = max(record.destination_line_ids, key=lambda line: line.km_distance or 0.0)
                record.farthest_km_destination = farthest
            else:
                record.farthest_km_destination = False


    # ==================== FACTURACIÓN DE DESTINOS ====================
    can_invoice_freight = fields.Boolean(
        string='Puede Facturar Destinos',
        compute='_compute_can_invoice_freight',
        store=True, 
        tracking=True
    )

    @api.depends('destination_line_ids', 'invoice_id')
    def _compute_can_invoice_freight(self):
        """
        Determina si se pueden facturar los destinos del viaje.
        
        Este método verifica si existen destinos facturables que no han sido facturados.
        El botón de facturación se mostrará solo si hay destinos pendientes de facturar.
        """
        for record in self:
            record.can_invoice_freight = bool(
                record.destination_line_ids.filtered(lambda d: d.billable and not d.invoiced)
            )

        #d: d.billable and not d.invoiced

    def action_invoice_freight(self):
        self.ensure_one()


        """ if self.estado_viaje != 'finalizado_total':
            raise UserError('No puede facturar el Flete hasta haberlo cerrado.') """
        
        # Diario de ventas relacionado con la compañía del viaje
        journal = self.env['account.journal'].search([
            ('type', '=', 'sale'),
            ('company_id', '=', self.company_id.id)
        ], limit=1)
        if not journal:
            raise UserError('No hay un diario de ventas configurado para esta compañía.')

        """
        Genera una factura para los destinos del viaje.
        
        Este método:
        1. Filtra los destinos facturables no facturados
        2. Crea una factura con las líneas de destino
        3. Marca los destinos como facturados
        4. Relaciona la factura con el viaje
        
        Raises:
            UserError: Si no hay destinos facturables
        """
        

        journal = self.env['account.journal'].search([
            ('type', '=', 'sale'),
            ('company_id', '=', self.company_id.id)
        ], limit=1)
        if not journal:
            raise UserError('No hay un diario de ventas configurado para esta compañía.')

        billable_destinations = self.destination_line_ids.filtered(
            lambda d: d.billable and not d.invoiced
        )
        if not billable_destinations:
            raise UserError('No hay destinos facturables para generar la factura.')

        invoice_lines = []
        for line in billable_destinations:
            invoice_lines.append((0, 0, {
                'name': line.name,
                'product_id': line.product_id.id,
                'quantity': line.destination_amount,
                'price_unit': line.destination_price,
                'account_id': line.account_id.id,
                'peso': line.weight_destination,
            }))

        viaje_record = self.env['gestion.viaje'].search([('name', '=', self.name)], limit=1)
        if not viaje_record:
            raise UserError('No se encontró un viaje con ese código')

        invoice = self.env['account.move'].create({
            'move_type': 'out_invoice',
            'partner_id': self.cliente_id.id,
            'invoice_date': fields.Date.today(),
            'currency_id': self.currency_id.id,
            'invoice_line_ids': invoice_lines,
            'x_viaje_vinculado': viaje_record.id,
            'viaje_relacionado_directo_id': self.id,
            'peso': self.x_studio_peso_total_de_viaje,
            'total_quantity': self.x_studio_peso_total_de_viaje,
        })

        billable_destinations.invoiced = True
        self.freight_invoice_id = invoice.id


        ###############################################################################################
        #si el viaje esta en estado finalizado parcial o cerrado
        #verifica si hay lineas de gasto, destinos, incentivos o productos que no se haya facturado
        if self.estado_viaje in ['finalizado', 'finalizado_total']:
            if (self.expense_line_ids.filtered(lambda line: not line.invoiced) or
                self.destination_line_ids.filtered(lambda d: d.billable and not d.invoiced) or
                self.incentive_line_ids.filtered(lambda line: not line.invoiced) or
                self.product_line_ids.filtered(lambda line: not line.invoiced)):
                self.estado_viaje = 'finalizado'
        ###############################################################################################

        return {
            'type': 'ir.actions.act_window',
            'name': 'Factura de Flete',
            'res_model': 'account.move',
            'view_mode': 'form',
            'res_id': invoice.id,
            'target': 'current',
        }

    # ==================== CONTROL DE ESTADOS INICIALES ====================
    @api.onchange('cliente_id')
    def _onchange_cliente_id(self):
        """
        Actualiza el estado del viaje cuando se asigna un cliente.
        
        Este método se ejecuta automáticamente cuando se selecciona un cliente.
        Cambia el estado del viaje a 'pendiente' cuando se asigna un cliente.
        """
        if self.cliente_id:
            self.estado_viaje = 'pendiente'

    @api.model_create_multi
    def create(self, vals_list):
        """
        Genera el número de secuencia para el viaje al crearlo.
        
        Este método:
        1. Se ejecuta al crear un nuevo viaje
        2. Genera un número de secuencia único si el nombre es 'Nuevo'
        3. Asigna el número generado como nombre del viaje
        """
        for vals in vals_list:
            if vals.get('name', 'Nuevo') == 'Nuevo':
                vals['name'] = self.env['ir.sequence'].next_by_code('gestion.viaje')
        return super().create(vals_list)

    # ==================== FACTURACIÓN DE INCENTIVOS ====================
    can_invoice_incentives = fields.Boolean(
        string='Puede Facturar Incentivos',
        compute='_compute_can_invoice_incentives',
        store=True, 
        tracking=True
    )

    @api.depends('incentive_line_ids', 'incentive_invoice_id')
    def _compute_can_invoice_incentives(self):
        """
        Determina si se pueden facturar los incentivos del viaje.
        
        Este método verifica si existen incentivos no facturados.
        El botón de facturación se mostrará solo si hay incentivos pendientes de facturar.
        """
        for record in self:
            record.can_invoice_incentives = bool(
                record.incentive_line_ids.filtered(lambda line: not line.invoiced)
            )

    def action_invoice_incentives(self):
        """
        Genera una factura para los incentivos del viaje.
        
        Este método:
        1. Verifica que existan líneas de incentivo
        2. Filtra las líneas no facturadas
        3. Crea una factura con las líneas de incentivo
        4. Marca las líneas como facturadas
        5. Relaciona la factura con el viaje
        
        Raises:
            UserError: Si no hay líneas de incentivo o si no hay incentivos para facturar
        """
        self.ensure_one()

        if not self.incentive_line_ids:
            raise UserError('No hay líneas de incentivo agregadas.')
        
        lines_to_invoice = self.incentive_line_ids.filtered(
            lambda line: not line.invoiced
        )
        if not lines_to_invoice:
            raise UserError('No hay líneas de incentivo para facturar.')
        
        invoice_lines = []
        for line in lines_to_invoice:
            invoice_lines.append((0, 0, {
                'product_id': line.product_id.id,
                'name': line.name,
                'quantity': 1,
                'account_id': line.account_incentive_id.id,
                'price_unit': line.amount,
            }))

        invoice = self.env['account.move'].create({
            'move_type': 'in_invoice',
            'partner_id': self.chofer_id.id,
            'invoice_date': fields.Date.today(),
            'currency_id': self.currency_id.id,
            'invoice_line_ids': invoice_lines,
            'x_viaje_vinculado': self.id,
            'journal_id': self.journal_id.id,
        })

        lines_to_invoice.invoiced = True
        self.incentive_invoice_id = invoice.id

        ###############################################################################################
        #si el viaje esta en estado finalizado parcial o cerrado
        #verifica si hay lineas de gasto, destinos, incentivos o productos que no se haya facturado
        if self.estado_viaje in ['finalizado', 'finalizado_total']:
            if (self.expense_line_ids.filtered(lambda line: not line.invoiced) or
                self.destination_line_ids.filtered(lambda d: d.billable and not d.invoiced) or
                self.incentive_line_ids.filtered(lambda line: not line.invoiced) or
                self.product_line_ids.filtered(lambda line: not line.invoiced)):
                self.estado_viaje = 'finalizado'
        ###############################################################################################

        #bloquea los campos de la linea de incentivo que se facturo
        """ for line in lines_to_invoice:
            line.invoiced = True
            line.state = 'facturado' """

        return {
            'type': 'ir.actions.act_window',
            'name': 'Factura de Incentivos',
            'res_model': 'account.move',
            'view_mode': 'form',
            'res_id': invoice.id,
            'target': 'current',
        }
    

    ###############################################################################################################
    ## Facturación Descuento de Incentivos y Nota de credidto para factura flete
    ###############################################################################################################
    invoice_driver_discount_ids = fields.Many2one(
        'account.move',
        string='Facturas de Cliente Relacionada',
        readonly=False,
        tracking=True,
        domain=[('move_type', '=', 'out_invoice'), ('state', '=', 'posted')]
    )

    def action_invoice_supplier_credit_notes(self):
        self.ensure_one()

        discount_lines = self.discount_incentive_line_ids.filtered(lambda l: not l.invoiced)
        if not discount_lines:
            raise UserError('No hay descuentos de incentivo pendientes de facturar.')

        lines_credit = discount_lines.filtered(lambda l: l.credit_note_line and l.invoice_discount_incentive_ids)
        credit_note = False
        for factura in lines_credit.mapped('invoice_discount_incentive_ids'):
            lines_for_factura = lines_credit.filtered(lambda l: l.invoice_discount_incentive_ids and l.invoice_discount_incentive_ids.id == factura.id)
            if not lines_for_factura:
                continue

            credit_note_lines = []
            for line in lines_for_factura:
                account_id = (line.product_id.property_account_expense_id.id if line.product_id else False)
                credit_note_lines.append((0, 0, {
                    'name': line.name,
                    'product_id': line.product_id.id if line.product_id else False,
                    'quantity': line.product_qty or 1.0,
                    'price_unit': line.price_unit,
                    'account_id': account_id,
                }))
            credit_note = self.env['account.move'].create({
                'move_type': 'in_refund',
                'partner_id': factura.partner_id.id,
                'invoice_date': factura.invoice_date or fields.Date.today(),
                'date': factura.date or fields.Date.today(),
                'currency_id': factura.currency_id.id,
                'invoice_line_ids': credit_note_lines,
                'x_viaje_vinculado': self.id,
                'chofer': self.chofer_id.id,
                'cedula': self.doc_chofer or '',
                'journal_id': factura.journal_id.id,
                'company_id': factura.company_id.id,
                'reversed_entry_id': factura.id,
                'narration': f'Viaje {self.name} - Nota de crédito proveedor',
                'rate_usd': getattr(factura, 'rate_usd', 0.0),
            })
            lines_for_factura.write({'invoiced': True})

        if credit_note:
            return {
                'type': 'ir.actions.act_window',
                'res_model': 'account.move',
                'view_mode': 'form',
                'res_id': credit_note.id,
            }


    def action_invoice_customer_credit_notes(self):
        self.ensure_one()

        discount_lines = self.discount_incentive_line_ids.filtered(lambda l: not l.invoiced)
        if not discount_lines:
            raise UserError('No hay descuentos de incentivo pendientes de facturar.')

        lines_no_credit = discount_lines.filtered(lambda l: not l.credit_note_line)
        factura_relacionada = self.invoice_driver_discount_ids
        credit_note = False
        if factura_relacionada and lines_no_credit:
            lines_to_process = lines_no_credit.filtered(lambda l: not l.invoiced)
            if lines_to_process:
                credit_note_lines = []
                for line in lines_to_process:
                    account_id = (line.product_id.property_account_income_id.id if line.product_id else False)
                    credit_note_lines.append((0, 0, {
                        'name': line.name,
                        'product_id': line.product_id.id if line.product_id else False,
                        'quantity': line.product_qty or 1.0,
                        'price_unit': line.price_unit,
                        'account_id': account_id,
                    }))
                credit_note = self.env['account.move'].create({
                    'move_type': 'out_refund',
                    'partner_id': factura_relacionada.partner_id.id,
                    'invoice_date': factura_relacionada.invoice_date or fields.Date.today(),
                    'date': factura_relacionada.date or fields.Date.today(),
                    'currency_id': factura_relacionada.currency_id.id,
                    'invoice_line_ids': credit_note_lines,
                    'x_viaje_vinculado': self.id,
                    'chofer': self.chofer_id.id,
                    'cedula': self.doc_chofer or '',
                    'journal_id': factura_relacionada.journal_id.id,
                    'company_id': factura_relacionada.company_id.id,
                    'reversed_entry_id': factura_relacionada.id,
                    'narration': f'Viaje {self.name} - Nota de crédito cliente',
                    'rate_usd': getattr(factura_relacionada, 'rate_usd', 0.0),
                })
                lines_to_process.write({'invoiced': True})

        if credit_note:
            return {
                'type': 'ir.actions.act_window',
                'res_model': 'account.move',
                'view_mode': 'form',
                'res_id': credit_note.id,
            }
    ###############################################################################################################
