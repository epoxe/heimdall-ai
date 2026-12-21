"""Economy forms that submit through Heimdall's existing command queue."""
import tkinter as tk
from tkinter import ttk

FORMS = {
    'Trade routes': ('trade routes', (
        ('Origin terminal', ''), ('Cargo capacity (SCU)', ''), ('Total budget (aUEC)', ''),
        ('Destination filter (optional)', ''), ('Trip cost (aUEC)', 'cost='),
        ('Trip time (minutes)', 'minutes='), ('Container size (SCU)', 'box='))),
    'Refinery comparison': ('refinery compare', (
        ('Refined commodity', ''), ('Raw quantity (SCU)', ''), ('Raw price / SCU (0 if unknown)', ''),
        ('Refined terminal, saved, or price 12000', ''), ('Method 1 (name,yield%,fee,hours)', ''),
        ('Method 2 (name,yield%,fee,hours)', ''), ('Method 3 (optional)', ''))),
    'Mining rock': ('mining rock', (
        ('Ore', ''), ('Rock volume equivalent (SCU)', ''), ('Concentration (%)', ''),
        ('Extraction recovery (%)', ''), ('Terminal, saved, or price 12000', ''))),
    'Raw mining sale': ('mining estimate', (
        ('Ore', ''), ('Raw quantity (SCU)', ''), ('Terminal, saved, or price 12000', ''))),
    'Salvage run': ('salvage estimate', (
        ('Commodity', ''), ('Recovered quantity (SCU)', ''),
        ('Terminal, saved, or price 12000', ''), ('Run cost (aUEC)', 'cost='),
        ('Run duration (minutes)', 'minutes='))),
    'Market lookup': ('market price', (('Commodity', ''), ('Terminal filter (optional)', ''))),
    'Save a terminal price': ('price save', (
        ('Commodity', ''), ('Sale price per SCU', ''), ('Terminal (optional)', ''))),
    'Add or replace cargo': ('cargo set', (('Commodity', ''), ('Quantity (SCU)', ''), ('Cost per SCU', ''))),
    'Cargo quote': ('cargo value', (('Terminal filter (optional)', ''),)),
}

REQUIRED = {
    'trade routes': (0, 1, 2), 'refinery compare': (0, 1, 2, 4, 5), 'mining rock': (0, 1, 2, 3),
    'mining estimate': (0, 1), 'salvage estimate': (0, 1), 'market price': (0,),
    'price save': (0, 1), 'cargo set': (0, 1, 2), 'cargo value': (),
}


def form_command(form, values, verified=False):
    command, fields = FORMS[form]
    values = [value.strip() for value in values]
    if any('|' in value for value in values):
        raise ValueError('Use the individual fields without a pipe character.')
    missing = [fields[i][0] for i in REQUIRED[command] if not values[i]]
    if missing:
        raise ValueError('Enter ' + ', '.join(missing) + '.')
    args = [prefix + value for (_, prefix), value in zip(fields, values) if value]
    if command == 'trade routes' and verified:
        args.append('verified')
    return ' | '.join([command, *args])


def show(app):
    prior = getattr(app, 'economy_window', None)
    if prior is not None and prior.winfo_exists():
        prior.lift()
        return
    window = tk.Toplevel(app.root)
    app.economy_window = window
    window.title('Heimdall Economy Planner')
    window.transient(app.root)
    window.resizable(True, False)
    panel = ttk.Frame(window, padding=16)
    panel.pack(fill='both', expand=True)
    panel.columnconfigure(1, weight=1)

    selected = tk.StringVar(window, value='Trade routes')
    ttk.Label(panel, text='Calculation').grid(row=0, column=0, sticky='w', padx=(0, 12), pady=4)
    picker = ttk.Combobox(panel, textvariable=selected, values=list(FORMS), state='readonly', width=28)
    picker.grid(row=0, column=1, sticky='ew', pady=4)
    fields_panel = ttk.Frame(panel)
    fields_panel.grid(row=1, column=0, columnspan=2, sticky='ew', pady=(6, 0))
    fields_panel.columnconfigure(1, weight=1)
    error = tk.StringVar(window)
    ttk.Label(panel, textvariable=error, wraplength=420).grid(row=2, column=0, columnspan=2, sticky='w', pady=5)
    verified = tk.BooleanVar(window, value=False)
    entries = []

    def populate(event=None):
        for child in fields_panel.winfo_children():
            child.destroy()
        entries.clear()
        error.set('')
        _, fields = FORMS[selected.get()]
        for row,(label, _) in enumerate(fields):
            ttk.Label(fields_panel, text=label).grid(row=row, column=0, sticky='w', padx=(0,12), pady=4)
            entry = ttk.Entry(fields_panel, width=30)
            entry.grid(row=row, column=1, sticky='ew', pady=4)
            entries.append(entry)
        if selected.get() == 'Trade routes':
            ttk.Checkbutton(fields_panel, text='Require reported stock and demand',
                            variable=verified).grid(row=len(entries), column=0, columnspan=2, sticky='w')

    def submit(event=None):
        try:
            command = form_command(selected.get(), [entry.get() for entry in entries], verified.get())
        except ValueError as exc:
            error.set(str(exc))
            return
        app.queue_question(command)
        window.destroy()

    picker.bind('<<ComboboxSelected>>', populate)
    window.bind('<Return>', submit)
    ttk.Button(panel, text='Run in Heimdall', style='Primary.TButton', command=submit).grid(row=3,column=1,sticky='e')
    populate()
