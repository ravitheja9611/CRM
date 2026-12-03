#!/usr/bin/env python3
"""
Simple Lead & Installation Pipeline CRM (Single-File Edition)
=============================================================
A zero-dependency (standard library only), self-hosted open-source CRM
built with Python's built-in HTTP server and SQLite3.

Usage:
    python simple_lead_crm.py

Then open http://127.0.0.1:8000 in your browser.
License: MIT
"""

import html
import sqlite3
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer

DB_NAME = "crm.db"
HOST = "127.0.0.1"
PORT = 8000
STAGES = ["New Lead", "Site Survey", "Quotation Sent", "Approved", "Installed"]


def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS leads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT NOT NULL,
                city TEXT,
                capacity_kw REAL,
                stage TEXT DEFAULT 'New Lead'
            )
            """
        )


def render_page(leads):
    rows_html = ""
    for lead_id, name, phone, city, capacity_kw, stage in leads:
        options = "".join(
            f'<option value="{html.escape(s)}" {"selected" if s == stage else ""}>{html.escape(s)}</option>'
            for s in STAGES
        )
        rows_html += f"""
        <tr>
            <td>{html.escape(name)}</td>
            <td>{html.escape(phone)}</td>
            <td>{html.escape(city or '-')}</td>
            <td>{capacity_kw if capacity_kw is not None else '-'}</td>
            <td><strong>{html.escape(stage)}</strong></td>
            <td>
                <form method="POST" action="/stage" style="margin:0;">
                    <input type="hidden" name="id" value="{lead_id}">
                    <select name="stage" onchange="this.form.submit()">
                        {options}
                    </select>
                </form>
            </td>
        </tr>
        """

    if not rows_html:
        rows_html = '<tr><td colspan="6" style="text-align:center;color:#666;">No leads added yet. Add your first lead above.</td></tr>'

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Simple Lead & Pipeline CRM</title>
    <style>
        body {{ font-family: system-ui, -apple-system, sans-serif; max-width: 900px; margin: 40px auto; padding: 0 16px; color: #222; }}
        h2 {{ margin-bottom: 16px; }}
        form.add-form {{ display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 24px; }}
        input, select, button {{ padding: 8px 10px; font-size: 14px; border: 1px solid #ccc; border-radius: 4px; }}
        button {{ background: #1a73e8; color: #fff; border: none; cursor: pointer; font-weight: 600; }}
        button:hover {{ background: #1557b0; }}
        table {{ width: 100%; border-collapse: collapse; }}
        th, td {{ border: 1px solid #ddd; padding: 10px; text-align: left; }}
        th {{ background-color: #f5f7fa; }}
    </style>
</head>
<body>
    <h2>Simple Lead & Installation Pipeline CRM</h2>
    <form class="add-form" method="POST" action="/add">
        <input type="text" name="name" placeholder="Customer Name" required>
        <input type="text" name="phone" placeholder="Phone Number" required>
        <input type="text" name="city" placeholder="City">
        <input type="number" step="0.5" name="capacity_kw" placeholder="System Size (kW)">
        <button type="submit">Add Lead</button>
    </form>
    <table>
        <thead>
            <tr>
                <th>Name</th>
                <th>Phone</th>
                <th>City</th>
                <th>Size (kW)</th>
                <th>Stage</th>
                <th>Update Stage</th>
            </tr>
        </thead>
        <tbody>
            {rows_html}
        </tbody>
    </table>
</body>
</html>"""


class CRMHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/":
            self.send_error(404)
            return
        with sqlite3.connect(DB_NAME) as conn:
            leads = conn.execute("SELECT id, name, phone, city, capacity_kw, stage FROM leads ORDER BY id DESC").fetchall()
        page = render_page(leads).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(page)))
        self.end_headers()
        self.wfile.write(page)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length).decode("utf-8")
        data = urllib.parse.parse_qs(body)

        if self.path == "/add":
            name = data.get("name", [""])[0].strip()
            phone = data.get("phone", [""])[0].strip()
            city = data.get("city", [""])[0].strip()
            cap_raw = data.get("capacity_kw", [""])[0].strip()
            capacity = float(cap_raw) if cap_raw else None
            if name and phone:
                with sqlite3.connect(DB_NAME) as conn:
                    conn.execute(
                        "INSERT INTO leads (name, phone, city, capacity_kw) VALUES (?, ?, ?, ?)",
                        (name, phone, city, capacity),
                    )
        elif self.path == "/stage":
            lead_id = data.get("id", [""])[0]
            stage = data.get("stage", [""])[0]
            if lead_id.isdigit() and stage in STAGES:
                with sqlite3.connect(DB_NAME) as conn:
                    conn.execute("UPDATE leads SET stage = ? WHERE id = ?", (stage, int(lead_id)))

        self.send_response(303)
        self.send_header("Location", "/")
        self.end_headers()


if __name__ == "__main__":
    init_db()
    print(f"Running Simple Lead CRM at http://{HOST}:{PORT}")
    HTTPServer((HOST, PORT), CRMHandler).serve_forever()
