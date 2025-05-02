{
    'name': 'Planificacion de Viajes',
    'version': '1.0',
    'depends': ['base', 'hr', 'fleet', 'stock'],
    'author': 'HELP-DES',
    'category': 'Travel Management',
    'description': 'Gestión de viajes',
    'data': [
        'security/ir.model.access.csv',
        'views/viaje_form.xml',
        'views/viaje_list.xml',
        'views/viaje_menu.xml',
    ],
    'installable': True,
    'application': True,
}
