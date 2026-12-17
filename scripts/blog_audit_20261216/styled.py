"""Markup helpers in the style of blog article 346 (inline styles only, no theme classes)."""
TH_COL = 'background:#eef7e1;color:#2a3a14;font-weight:600;text-align:left;vertical-align:bottom;padding:12px 14px;border-bottom:2px solid #71be00;'
TH_ROW = 'font-weight:600;text-align:left;vertical-align:top;padding:11px 14px;border-top:1px solid #e8ede4;color:#2a3a14;'
TD = 'vertical-align:top;padding:11px 14px;border-top:1px solid #e8ede4;'
WRAP = 'overflow-x:auto;-webkit-overflow-scrolling:touch;margin:18px 0 26px;border:1px solid #dfe6d6;border-radius:10px;'
TABLE = 'width:100%;min-width:560px;border-collapse:collapse;font-size:14px;line-height:1.5;color:#212529;margin:0;'


def table(head, rows):
    """head: list of column titles; rows: list of lists, first cell becomes the row header."""
    h = ''.join('<th scope="col" style="%s">%s</th>' % (TH_COL, c) for c in head)
    body = []
    for i, r in enumerate(rows):
        tr = '<tr style="background:#fafcf7;">' if i % 2 else '<tr>'
        cells = '<th scope="row" style="%s">%s</th>' % (TH_ROW, r[0]) + ''.join('<td style="%s">%s</td>' % (TD, c) for c in r[1:])
        body.append(tr + cells + '</tr>')
    return '<div style="%s"><table style="%s"><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (WRAP, TABLE, h, ''.join(body))
