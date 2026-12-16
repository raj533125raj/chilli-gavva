"""Concrete buyer setup instructions shared by draft copy and real file builders."""
import re


def guide(spec):
    buyer = str(spec.get('listing', {}).get('buyer') or 'people keeping their own planning records')
    buyer = re.sub(r'(?i)neurodivergent|adhd', 'busy', buyer)
    sheets = spec.get('sheets') or []
    pages = spec.get('pages') or []
    if sheets:
        part = sheets[0]
        columns = part.get('columns') or []
        rows = part.get('rows') or []
        name = part['name']
        values = rows[0] if rows else []
        example = []
        for i, col in enumerate(columns[:4]):
            value = values[i] if i < len(values) else ''
            if col.get('type') in ('money', 'currency', 'number') or isinstance(value, (int, float)):
                value = '[amount]' if col.get('type') in ('money', 'currency') else 'your count'
            if value:
                example.append(f"{col['name']}: {value}")
        if not example:
            first = columns[0]['name'] if columns else 'Item'
            example = [f'{first}: Weekly review']
        steps = ['Save a copy of the workbook before entering your own records.',
                 f'Open {name}; use the filled example below, then enter your own row.',
                 'Review the recorded entries and calculated cells before your next update.']
    elif pages and isinstance(pages[0], dict):
        part = next((p for p in pages if p.get('sections')), pages[0])
        name = part.get('title') or 'the first page'
        sections = part.get('sections') or []
        field = sections[0].get('heading') if sections else 'Next step'
        example = [f'{field or "Next step"}: Prepare the weekly plan', 'Notes: Set aside ten minutes after breakfast']
        steps = ['Open the PDF matching your paper size; print a test page at actual size.',
                 f'Start with {name}; use the filled example below, then write your own entry.',
                 'Review the completed page and choose your next action.']
    else:
        # The guide itself contains a filled setup record, usable with every file format.
        name = 'this Start here guide'
        example = ['Next step: Prepare my first weekly review', 'Notes: Set aside ten minutes after breakfast']
        steps = ['Save your own copy of the included files.',
                 'Read this guide and try its filled setup record before entering your own details.',
                 'Enter your own records and review them before the next update.']
    return {'buyer': buyer, 'part': name, 'steps': steps, 'example': '; '.join(example)}


def markdown(spec):
    use = guide(spec)
    return '\n'.join(['## Start here', '', '### Who it is for', use['buyer'], '',
                       '### Three-step workflow', *[f'{i}. {s}' for i, s in enumerate(use['steps'], 1)],
                       '', '### Filled example', use['example'], '',
                       'Use the example as a guide; replace it with your own entry.', ''])


def draft_value(spec):
    """Only promise the Start here guide that build_product really writes."""
    part = re.sub(r'^(?:Tab|Page) \d+ ', '', spec['inside'][0]).split(' (')[0]
    # B12-U5: "who it is for and gives" read as a broken sentence to the store's clean-text gate ("for and").
    return (f' A Start here guide explains the intended buyer, gives a three-step workflow and shows one filled example. '
            f'Follow the step-by-step guide, try {part}, then replace the example with your own record.')


PROMPT = ('Include a Start here guide, who-it-is-for line, three numbered how-to steps and one filled example '
          'using actual fields from the listed contents. Explain this step-by-step workflow concretely; '
          'never claim automation, formulas or dashboards unless that builder makes them.\n')
