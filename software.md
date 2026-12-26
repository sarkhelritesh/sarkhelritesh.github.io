---
title: Software
description: "Open-source software from Ritesh Sarkhel's research group, Jantram, at IIT Kharagpur, including the Kolkata Durga Puja MCP server."
permalink: /software/
---
{% for s in site.data.software %}
<h2>{{ s.name }}</h2>
<p>{{ s.about }}</p>
<p class="more">{% for l in s.links %}<a href="{{ l.url }}" aria-label="{{ s.name }}: {{ l.label }}">{{ l.label }}</a>{% endfor %}</p>
{% endfor %}
