"""Local cargo ledger and on-demand UEX community market estimates."""
from collections import defaultdict
from decimal import Decimal, InvalidOperation, ROUND_FLOOR
import json
from pathlib import Path
import re
import time
from urllib.request import Request, urlopen

SOURCE = 'UEX community market data'
BASE_URL = 'https://api.uexcorp.uk/2.0/'
TTL = 1800
MAX_QUOTE_AGE = 7 * 86400
MAX_BYTES = 20_000_000
HELP = """ECONOMY COMMANDS
Market price for <commodity> [at <terminal>] — compare UEX prices
Trade routes | origin | cargo capacity SCU | budget aUEC [| destination] [| cost=2000] [| minutes=20] [| box=8] [| verified]
  Enter optional total trip costs, estimated trip time, a single container size, or require reported stock and demand.
Cargo set | commodity | SCU | unit cost — set or replace a manifest line
Cargo remove | commodity — remove a manifest line
Cargo manifest — review manually entered quantities and costs
Cargo value [| terminal] — value all lines at their best quotes or at one terminal
Mining estimate | ore | raw SCU [| terminal] — estimate raw sale using UEX quotes
Mining rock | ore | rock SCU equivalent | concentration percent | recovery percent [| terminal] — estimate recoverable ore and sale
Refinery estimate | refined commodity | raw SCU | yield percent | refinery fee [| terminal] — estimate refined outcome
Salvage estimate | commodity | SCU [| terminal] [| cost=5000] [| minutes=30] — calculate net proceeds and hourly rate
Refinery compare | commodity | raw SCU | raw price [| refined terminal] | method,yield%,fee,hours | method,yield%,fee,hours [...]
  Use price 12000 for a manual refined sale quote. Enter 0 as the raw price if unknown.
Price save | commodity | sale price per SCU [| terminal] — record your own recent quote
Price book — view manually recorded sale quotes and their age
Price forget | commodity — remove a saved quote
Use saved in the terminal field of a mining, refinery or salvage estimate to reuse your own quote. Saved quotes expire for calculations after 7 days.
Economy report — observed balance changes and hourly rates by ship and activity
Use decimals or comma-grouped numbers. Replace an estimate's terminal with price 12000 to enter a manual sale quote per SCU. Mining rock needs volume equivalent in SCU. Rock mass alone cannot establish volume. For a refinery order that shows the finished volume, enter that volume with a yield of 100%. Costs and yields are your inputs. Verify demand and prices at the terminal."""
NUMBER = re.compile(r'(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]{1,6})?')


def key(value):
    return ' '.join(re.findall(r'\w+', str(value).casefold()))


def terminal_matches(row, query):
    requested = key(query).replace(' ', '')
    name = key(row.get('terminal_name') or '').replace(' ', '')
    code = key(row.get('terminal_code') or '').replace(' ', '')
    return not requested or requested in name or requested == code


def amount(value, *, zero=False, maximum=Decimal('1000000000000')):
    s = str(value).strip()
    if len(s) > 30 or not NUMBER.fullmatch(s):
        raise ValueError('Use a number such as 32, 12.5, or 125,000.')
    try:
        result = Decimal(s.replace(',', ''))
    except InvalidOperation as exc:
        raise ValueError('Invalid number.') from exc
    if result < 0 or not zero and result == 0 or result > maximum:
        raise ValueError(f'The value must be {"at least zero" if zero else "positive"} and at most {maximum:,}.')
    return result


def optional_amount(value):
    try:
        return amount(value)
    except ValueError:
        return None


def money(value):
    return f'{value:,.0f} aUEC'


def volume(value):
    return format(value.normalize(), 'f') + ' SCU'


def command(text):
    parts = [p.strip() for p in str(text).split('|')]
    name = key(parts[0])
    name = re.sub(r'^(?:hey )?(?:heimdall |computer )', '', name)
    reports = {'economy help','economy report','cargo manifest','cargo value','cargo set','cargo remove',
               'trade routes','mining estimate','mining rock','refinery estimate','refinery compare','salvage estimate','market price',
               'price save','price book','price forget'}
    if name in reports:
        return name, parts[1:]
    match = re.match(r'^(?:market price for|price check for)\s+(.+)', name)
    if match and len(parts) == 1:
        commodity, sep, terminal = match[1].partition(' at ')
        return 'market price', [commodity, terminal] if sep else [commodity]
    return None


class Market:
    def __init__(self, path, fetch=None, clock=time.time):
        self.path = Path(path)
        self.clock = clock
        self.fetch = fetch or self.download
        self.cache = {}
        self.last_failure = {}
        try:
            saved = json.loads(self.path.read_text(encoding='utf-8'))
            self.cache = {k: v for k, v in saved.items() if isinstance(v, dict)
                          and isinstance(v.get('rows'), list) and isinstance(v.get('at'), (float, int))}
        except (OSError, ValueError, AttributeError):
            pass

    @staticmethod
    def download(endpoint):
        req = Request(BASE_URL + endpoint, headers={'User-Agent': 'Heimdall/1.9.1'})
        with urlopen(req, timeout=8) as response:
            data = response.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError('Market response exceeds size limit')
        payload = json.loads(data)
        if payload.get('status') != 'ok' or not isinstance(payload.get('data'), list):
            raise ValueError('Unexpected UEX response')
        return payload['data']

    def rows(self, endpoint):
        now = self.clock()
        entry = self.cache.get(endpoint)
        if entry and 0 <= now - entry['at'] <= TTL:
            return entry['rows'], False
        if now - self.last_failure.get(endpoint, -1e9) >= 60:
            try:
                raw = self.fetch(endpoint)
                if not isinstance(raw, list) or not raw:
                    raise ValueError('Empty market response')
                fields = ('id', 'id_commodity','id_terminal','name','code','commodity_name','commodity_code','terminal_name','terminal_code',
                          'price_buy','price_sell','scu_buy','scu_sell','scu_sell_stock','container_sizes','date_modified','date_added','is_illegal','is_volatile_qt')
                rows = [{f: row[f] for f in fields if f in row} for row in raw if isinstance(row, dict)]
                self.cache[endpoint] = {'at': now, 'rows': rows}
                try:
                    tmp = self.path.with_suffix('.tmp')
                    tmp.write_text(json.dumps(self.cache, separators=(',', ':')), encoding='utf-8')
                    tmp.replace(self.path)
                except OSError:
                    pass
                return rows, False
            except (OSError, ValueError, TypeError, AttributeError):
                self.last_failure[endpoint] = now
        if entry and 0 <= now - entry['at'] <= MAX_QUOTE_AGE:
            return entry['rows'], True
        raise ValueError('UEX market prices are unavailable. Try later or enter your cargo quantities and costs locally.')

    def fresh(self, row):
        stamp = row.get('date_modified') or row.get('date_added')
        return type(stamp) in (float, int) and -300 <= self.clock() - stamp <= MAX_QUOTE_AGE

    def quote_lines(self, rows, commodity, terminal='', raw=False):
        needle = key(commodity)
        if not needle:
            return []
        spellings = {needle}
        if raw:
            bare = needle.removesuffix(' raw')
            spellings.update((bare, bare + ' raw'))
            if bare == 'quantanium':
                spellings.update(('quantainium', 'quantainium raw'))
        matches = [r for r in rows if spellings.intersection((key(r.get('commodity_name','')), key(r.get('commodity_code') or '')))
                   and terminal_matches(r, terminal)
                   and self.fresh(r)]
        return matches

    def trade_rows(self, require_catalog=False):
        rows, cached = self.rows('commodities_prices_all')
        try:
            catalog, old_catalog = self.rows('commodities')
        except ValueError:
            if require_catalog:
                raise
            return rows, cached
        by_id = {row.get('id'): row for row in catalog if type(row.get('id')) is int}
        enriched = []
        for row in rows:
            item = by_id.get(row.get('id_commodity'), {})
            enriched.append({**row, 'commodity_code': row.get('commodity_code') or item.get('code'),
                             'is_illegal': item.get('is_illegal'), 'is_volatile_qt': item.get('is_volatile_qt'),
                             'has_catalog': bool(item)})
        return enriched, cached or old_catalog

    def raw(self):
        return self.rows('commodities_raw_prices_all')


class Economy:
    def __init__(self, cargo_path, market):
        self.path = Path(cargo_path)
        self.market = market
        self.cargo = {}
        self.error = None
        try:
            saved = json.loads(self.path.read_text(encoding='utf-8'))
            for cargo_key, row in saved.items():
                self.cargo[cargo_key] = (str(row[0]), amount(row[1]), amount(row[2], zero=True))
        except FileNotFoundError:
            pass
        except (OSError, ValueError, TypeError, IndexError, AttributeError):
            self.cargo.clear()
            self.error = 'Cargo ledger could not be read. The original file was kept.'
        self.price_path = self.path.with_name('manual_market_quotes.json')
        self.prices = {}
        self.price_error = None
        try:
            saved_prices = json.loads(self.price_path.read_text(encoding='utf-8'))
            for item_key, item in saved_prices.items():
                if not isinstance(item, dict) or type(item.get('at')) not in (int, float):
                    raise ValueError('Invalid recorded quote')
                self.prices[item_key] = (str(item['name']), amount(item['price']), str(item['terminal']), item['at'])
        except FileNotFoundError:
            pass
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            self.prices.clear()
            self.price_error = 'The saved price book could not be read. Its original file was kept.'

    def save_prices(self, records):
        if self.price_error:
            raise ValueError(self.price_error)
        try:
            tmp = self.price_path.with_suffix('.tmp')
            payload = {k: dict(name=v[0], price=format(v[1], 'f'), terminal=v[2], at=v[3]) for k,v in records.items()}
            tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding='utf-8')
            tmp.replace(self.price_path)
        except OSError as exc:
            raise ValueError('The price book could not be saved.') from exc
        self.prices = records

    def price_command(self, op, args):
        if op == 'price book' and not args:
            if self.price_error or not self.prices:
                return self.price_error or 'Your local price book is empty.', ''
            lines = ['LOCAL SALE QUOTES']
            for name, price, terminal, at in self.prices.values():
                age = self.market.clock() - at
                status = 'expired' if not 0 <= age <= MAX_QUOTE_AGE else f'{age / 3600:.1f} hours old'
                lines.append(f'{name} | {money(price)}/SCU | {terminal} | {status}')
            return 'Your saved sale quotes are in the terminal.', '\n'.join(lines)
        if op == 'price save' and len(args) in (2, 3) and key(args[0]):
            name = args[0][:100]
            terminal = args[2][:100] if len(args) == 3 and args[2] else 'Terminal not named'
            self.save_prices({**self.prices, key(name): (name, amount(args[1]), terminal, self.market.clock())})
            return f'Saved your sale quote for {name}.', ''
        if op == 'price forget' and len(args) == 1:
            replacement = dict(self.prices)
            if replacement.pop(key(args[0]), None) is None:
                return 'There is no saved quote for that commodity.', ''
            self.save_prices(replacement)
            return 'Saved quote removed.', ''
        return 'Check the price book command format in the terminal.', HELP


    def save(self, replacement):
        if self.error:
            raise ValueError(self.error)
        try:
            tmp = self.path.with_suffix('.tmp')
            tmp.write_text(json.dumps({k: [v[0], format(v[1], 'f'), format(v[2], 'f')] for k, v in replacement.items()}, ensure_ascii=False), encoding='utf-8')
            tmp.replace(self.path)
        except OSError as exc:
            raise ValueError('Cargo changes could not be saved.') from exc
        self.cargo = replacement

    def market_note(self, cached):
        return SOURCE + (' (cached fallback)' if cached else '') + '. Quote reports up to seven days old. Verify terminal inventory, demand, legality and container sizes.'

    def sell(self, rows, commodity, terminal, raw=False):
        offers = []
        for row in self.market.quote_lines(rows, commodity, terminal, raw=raw):
            price = optional_amount(row.get('price_sell'))
            if price:
                offers.append((price, row.get('terminal_name') or 'Unknown terminal', row))
        # Repeated provider rows must not multiply a terminal's available demand.
        by_terminal = {}
        for price, name, row in offers:
            terminal_key = row.get('id_terminal') or key(name)
            stamp = row.get('date_modified') or row.get('date_added')
            prior = by_terminal.get(terminal_key)
            if prior is None or stamp > prior[0] or (stamp == prior[0] and price < prior[1]):
                by_terminal[terminal_key] = (stamp, price, name, row)
        return sorted(((price, name, row) for _, price, name, row in by_terminal.values()),
                      key=lambda offer: offer[0], reverse=True)

    def execute(self, op, args, session):
        try:
            if op == 'economy help':
                return 'Economy commands are listed in the terminal.', HELP
            if op == 'economy report':
                return session.economy_report()
            if op == 'cargo set' and len(args) == 3 and key(args[0]):
                name, qty, cost = args
                next_cargo = dict(self.cargo)
                next_cargo[key(name)] = (name[:100], amount(qty), amount(cost, zero=True))
                self.save(next_cargo)
                return f'Saved {volume(next_cargo[key(name)][1])} of {name[:100]} in the cargo manifest.', ''
            if op == 'cargo remove' and len(args) == 1 and key(args[0]) in self.cargo:
                next_cargo = dict(self.cargo)
                del next_cargo[key(args[0])]
                self.save(next_cargo)
                return 'Cargo line removed.', ''
            if op == 'cargo manifest' and not args:
                lines = [f'{name}: {volume(qty)}, cost basis {money(qty * cost)}' for name, qty, cost in self.cargo.values()]
                return ('The cargo manifest is in the terminal.', 'CARGO MANIFEST\n'+'\n'.join(lines)) if lines else (self.error or 'Your cargo manifest is empty.', '')
            if op == 'cargo value' and len(args) <= 1:
                return self.cargo_value(args[0] if args else '')
            if op == 'market price' and len(args) in (1, 2) and args[0]:
                return self.price(*args)
            if op == 'trade routes' and len(args) >= 3 and key(args[0]):
                destination, options = self.trip_options(args[3:], route=True)
                return self.routes(args[0], amount(args[1]), amount(args[2]), destination, **options)
            if op.startswith('price '):
                return self.price_command(op, args)
            if op == 'refinery compare' and len(args) >= 5:
                return self.refinery_compare(args)
            if op == 'salvage estimate' and len(args) >= 2:
                terminal, options = self.trip_options(args[2:])
                return self.estimate(op, args[0], amount(args[1]), terminal, options['cost'], options['minutes'])
            if op == 'mining estimate' and len(args) in (2, 3):
                return self.estimate(op, args[0], amount(args[1]), args[2] if len(args) == 3 else '', Decimal(0))
            if op == 'mining rock' and len(args) in (4, 5):
                rock_volume = amount(args[1])
                concentration = amount(args[2], maximum=Decimal(100))
                recovery = amount(args[3], maximum=Decimal(100))
                ore_volume = rock_volume * concentration * recovery / 10000
                spoken, detail = self.estimate('mining estimate', args[0], ore_volume,
                                               args[4] if len(args) == 5 else '', Decimal(0))
                inputs = f'Estimated recoverable ore: {volume(ore_volume)} at {concentration}% concentration and {recovery}% recovery. Rock input must be volume-equivalent SCU.'
                return spoken, inputs + ('\n' + detail if detail else '')
            if op == 'refinery estimate' and len(args) in (4, 5):
                yield_percent = amount(args[2], maximum=Decimal(100))
                return self.estimate(op, args[0], amount(args[1]) * yield_percent / 100,
                                     args[4] if len(args) == 5 else '', amount(args[3], zero=True))
            if op == 'cargo remove' and len(args) == 1:
                return 'That commodity is absent from the cargo manifest.', ''
            return 'Check the command format in the terminal.', HELP
        except ValueError as exc:
            return str(exc), ''

    def price(self, commodity, terminal=''):
        rows, cached = self.market.trade_rows()
        quotes = self.market.quote_lines(rows, commodity, terminal)
        sellers = sorted(((v, r.get('terminal_name') or 'Unknown terminal', r)
                          for r in quotes if (v := optional_amount(r.get('price_buy')))),
                         key=lambda offer: (offer[0], offer[1]))
        buyers = self.sell(rows, commodity, terminal)
        lines = [self.market_note(cached)]
        for price, name, row in sellers[:5]:
            stock = optional_amount(row.get('scu_buy'))
            availability = f'{volume(stock)} reported stock' if stock is not None else 'stock unverified'
            lines.append(f'Buy for {money(price)}/SCU at {name} | {availability} {self.quote_age(row)}')
        for price, name, row in buyers[:5]:
            demand = self.demand(row)
            availability = f'{volume(demand)} reported demand' if demand is not None else 'demand unverified'
            lines.append(f'Sell for {money(price)}/SCU at {name} | {availability} {self.quote_age(row)}')
        if len(lines) == 1:
            return f'No recent UEX quote for {commodity}. Verify the exact commodity and terminal name.', ''
        return f'Market quotes for {commodity} are in the terminal.', '\n'.join(lines)

    @staticmethod
    def trip_options(fields, route=False):
        destination = ''
        options = {'cost': Decimal(0), 'minutes': None}
        if route:
            options.update(box=None, verified=False)
        seen = set()
        for field in fields:
            field = field.strip()
            name, sep, value = field.partition('=')
            name = name.strip().casefold()
            if route and name == 'verified' and not sep:
                if name in seen:
                    raise ValueError('Specify verified only once.')
                seen.add(name)
                options[name] = True
            elif sep and name in options and name != 'verified' and name not in seen:
                seen.add(name)
                options[name] = amount(value, zero=name == 'cost')
            elif not sep and 'destination' not in seen:
                seen.add('destination')
                destination = field
            else:
                raise ValueError('Check the trip options. Enter each option once.')
        if options.get('box') is not None and options['box'] not in (1, 2, 4, 8, 16, 24, 32):
            raise ValueError('Container size must be 1, 2, 4, 8, 16, 24, or 32 SCU.')
        return destination, options

    def sale_offers(self, name, terminal, raw=False):
        if not key(name):
            raise ValueError('Enter a commodity name or code.')
        manual = re.match(r'^price\s+(.+)$', terminal, re.IGNORECASE)
        if manual:
            return [(amount(manual[1]), 'manual quote', {})], 'Sale estimate uses your entered quote per SCU.'
        if terminal.casefold() == 'saved':
            item = self.prices.get(key(name))
            if not item or not 0 <= self.market.clock() - item[3] <= MAX_QUOTE_AGE:
                raise ValueError(f'No current saved quote for {name}. Use price save to record a terminal quote.')
            _, price, place, stamp = item
            age = (self.market.clock() - stamp) / 3600
            return [(price, place, {})], f'Sale estimate uses your saved quote from {age:.1f} hours ago.'
        rows, cached = self.market.raw() if raw else self.market.trade_rows()
        return self.sell(rows, name, terminal, raw=raw), self.market_note(cached)

    def full_load_offers(self, qty, offers):
        """Prefer offers that can take the stated volume when demand is reported."""
        return [offer for offer in offers if (demand := self.demand(offer[2])) is None or demand >= qty]

    def estimate(self, op, name, qty, terminal, fee, minutes=None):
        offers, source = self.sale_offers(name, terminal, raw=op=='mining estimate')
        if not offers:
            return f'No recent sale quote for {name}. Enter price and the unit price in the terminal field to calculate from your quote.', ''
        offers = self.full_load_offers(qty, offers)
        if not offers:
            return f'No quoted terminal has enough reported demand for {volume(qty)} of {name}. Try a smaller load.', ''
        price, station, row = offers[0]
        gross = price * qty
        net = gross - fee
        qualifier = ' | demand unverified' if row and self.demand(row) is None else ''
        lines = [source, f'{name} | {volume(qty)} | {station}{qualifier} {self.quote_age(row)}'.rstrip(),
                 f'Sale: {money(gross)} | entered cost: {money(fee)} | proceeds after cost: {money(net)}']
        if minutes:
            lines.append(f'Projected net per hour at {minutes} minutes: {money(net * 60 / minutes)}')
        lines.extend(f'{other}: {money(qty * p - fee)} after entered cost {self.quote_age(quote)}'.rstrip() for p, other, quote in offers[1:5])
        return f'Estimated proceeds for {name} are {money(net)} after the entered cost. Details are in the terminal.', '\n'.join(lines)

    def refinery_compare(self, args):
        name, raw_scu, raw_price, *rest = args
        qty = amount(raw_scu)
        raw_price = amount(raw_price, zero=True)
        terminal = ''
        if rest and len(rest[0].split(',')) != 4:
            terminal = rest.pop(0)
        if not 2 <= len(rest) <= 8:
            raise ValueError('Enter 2 to 8 refinery methods as name,yield percent,fee,hours. Write method numbers without comma grouping.')
        plans = []
        for method in rest:
            parts = [p.strip() for p in method.split(',')]
            if len(parts) != 4 or not parts[0]:
                raise ValueError('Each method needs name,yield percent,fee,hours.')
            title, yield_text, fee, hours = parts
            output = qty * amount(yield_text, maximum=Decimal(100)) / 100
            plans.append((title, output, amount(fee, zero=True), amount(hours)))
        if len({key(p[0]) for p in plans}) != len(plans):
            raise ValueError('Use a different name for every refinery method.')
        offers, source = self.sale_offers(name, terminal)
        if not offers:
            return f'No recent refined sale quote for {name}. Specify price and your quoted price per SCU, or use a saved quote.', ''
        raw_value = qty * raw_price
        ranked = []
        unavailable = []
        for title, output, fee, hours in plans:
            eligible = self.full_load_offers(output, offers)
            if not eligible:
                unavailable.append(f'{title}: {volume(output)} | reported demand too low at the quoted terminals')
                continue
            price, place, row = eligible[0]
            proceeds = output * price - fee
            added = proceeds - raw_value
            break_even = (fee + raw_value) / output
            ranked.append((proceeds, added, hours, title, output, fee, break_even, place, row))
        if not ranked:
            return 'Reported demand cannot take the output of any entered method.', '\n'.join(unavailable)
        ranked.sort(key=lambda plan: plan[0], reverse=True)
        lines = ['REFINERY COMPARISON', source, f'Input: {volume(qty)} of {name}']
        if raw_price:
            lines.append(f'Raw sale alternative: {money(raw_value)}. Added value per hour uses refinery processing time.')
        else:
            lines.append('Raw sale alternative unavailable. Break-even covers the entered refinery fee.')
        for net, added, hours, title, output, fee, break_even, place, row in ranked:
            line = f'{title} | {volume(output)} | {hours} h | fee {money(fee)} | {place} | net {money(net)} | break-even {money(break_even)}/SCU'
            if raw_price:
                line += f' | vs raw sale {money(added)} | {money(added/hours)}/processing hour'
            if row and self.demand(row) is None:
                line += ' | demand unverified'
            lines.append(line)
        if raw_price:
            best_hourly = max(ranked, key=lambda plan: plan[1] / plan[2])
            lines.append(f'Highest added value per processing hour: {best_hourly[3]}.')
        lines.extend(unavailable)
        if raw_price and ranked[0][0] <= raw_value:
            return 'Selling the raw ore yields at least as much as the entered refinery methods.', '\n'.join(lines)
        return f'{ranked[0][3]} has the highest estimated net proceeds at {money(ranked[0][0])}.', '\n'.join(lines)

    @staticmethod
    def demand(row):
        capacity = optional_amount(row.get('scu_sell'))
        if capacity is None:
            return None
        try:
            held = amount(row.get('scu_sell_stock'), zero=True)
        except ValueError:
            return None
        return max(Decimal(0), capacity - held)

    def quote_age(self, row):
        if not row:
            return ''
        at = row.get('date_modified') or row.get('date_added')
        hours = max(0, self.market.clock() - at) / 3600
        return f'(quote {hours:.1f}h old)'

    def cargo_value(self, terminal):
        if not self.cargo:
            return self.error or 'Your cargo manifest is empty.', ''
        rows, cached = self.market.trade_rows()
        lines = ['CARGO VALUE', self.market_note(cached)]
        if not terminal:
            lines.append('The valuation can include multiple stops and excludes any travel costs.')
        total = cost_basis = remaining = quoted = Decimal(0)
        conditional = False
        for name, qty, cost in self.cargo.values():
            offers = self.sell(rows, name, terminal)
            unfilled = qty
            fallback = None
            for price, place, row in offers:
                demand = self.demand(row)
                if demand is None:
                    if fallback is None:
                        fallback = (price, place, row)
                    continue
                fill = min(unfilled, demand)
                if fill <= 0:
                    continue
                unfilled -= fill
                total += fill * price
                cost_basis += fill * cost
                lines.append(f'{name}: {volume(fill)} at {place} | {money(fill * price)} gross {self.quote_age(row)}')
                if not unfilled:
                    break
            if fallback and unfilled:
                price, place, row = fallback
                total += unfilled * price
                cost_basis += unfilled * cost
                lines.append(f'{name}: {volume(unfilled)} at {place} | {money(unfilled * price)} conditional on demand {self.quote_age(row)}')
                conditional = True
                unfilled = Decimal(0)
            if unfilled:
                lines.append(f'{name}: {volume(unfilled)} without sufficient quoted demand')
            remaining += unfilled
            quoted += qty - unfilled
        qualifiers = ' (includes unverified demand)' if conditional else ''
        lines.append(f'Quoted {volume(quoted)}{qualifiers} | {money(total)} gross | {money(total-cost_basis)} over entered basis | {volume(remaining)} unpriced')
        if not quoted:
            return 'No manifest volume has a usable sale quote for that search.', '\n'.join(lines)
        coverage = 'Estimated quoted cargo value' if remaining or conditional else 'Estimated cargo value'
        return f'{coverage}: {money(total)}. Details are in the terminal.', '\n'.join(lines)

    def routes(self, origin, capacity, budget, destination, *, cost=Decimal(0), minutes=None, box=None, verified=False):
        rows, cached = self.market.trade_rows(require_catalog=True)
        buys, sells = defaultdict(list), defaultdict(list)
        for row in rows:
            code = key(row.get('commodity_code',''))
            terminal = row.get('terminal_name')
            if not code or not row['has_catalog'] or row['is_illegal'] or row['is_volatile_qt'] or not terminal or not self.market.fresh(row):
                continue
            if terminal_matches(row, origin) and (price := optional_amount(row.get('price_buy'))):
                buys[code].append((price, row))
            if terminal_matches(row, destination) and (price := optional_amount(row.get('price_sell'))):
                sells[code].append((price, row))
        candidates = []
        if cost >= budget:
            raise ValueError('Trip costs use up the entire budget. Increase the budget or lower the estimated costs.')
        for code, origins in buys.items():
            for buy, source in origins:
                for sell, target in sells.get(code, ()):
                    if sell <= buy or source['terminal_name'] == target['terminal_name']:
                        continue
                    stock = optional_amount(source.get('scu_buy'))
                    demand = self.demand(target)
                    unknown = stock is None or demand is None
                    if demand == 0 or verified and unknown:
                        continue
                    if box and any(str(int(box)) not in {v.strip() for v in str(row.get('container_sizes') or '').split(',')}
                                   for row in (source, target)):
                        continue
                    qty = min(capacity, max(Decimal(0), budget-cost) / buy, stock if stock is not None else capacity,
                              demand if demand is not None else capacity)
                    lot = box or Decimal(1)
                    qty = (qty / lot).to_integral_value(rounding=ROUND_FLOOR) * lot
                    net = (sell-buy)*qty-cost
                    if qty < lot or net <= 0:
                        continue
                    candidates.append((net, qty, buy*qty, source, target, unknown))
        candidates.sort(key=lambda row: row[0], reverse=True)
        lines = ['TRADE ROUTES', self.market_note(cached), f'Ranked by estimated net margin after {money(cost)} entered trip cost. Excludes known illegal or quantum-volatile cargo.']
        seen = set()
        for profit, qty, investment, src, dst, unknown in candidates:
            route = (src.get('commodity_code'), src['terminal_name'], dst['terminal_name'])
            if route in seen:
                continue
            seen.add(route)
            qualifier = ' | stock or demand unverified' if unknown else ' | reported stock and demand applied'
            roi = profit / (investment + cost) * 100
            hourly = f' | {money(profit*60/minutes)}/h at {minutes} min' if minutes else ''
            lines.append(f'{src.get("commodity_name") or route[0]} | {src["terminal_name"]} {self.quote_age(src)} → {dst["terminal_name"]} {self.quote_age(dst)} | {volume(qty)} | inventory cost {money(investment)} | net {money(profit)} | return {roi:.1f}%{hourly}{qualifier}')
            if len(seen) == 5:
                break
        if not seen:
            return 'No profitable recent UEX routes match those inputs. Try a terminal name or code and verify your budget.', '\n'.join(lines)
        return f'{len(seen)} estimated trade routes are in the terminal. Best estimated net margin is {money(candidates[0][0])}.', '\n'.join(lines)
