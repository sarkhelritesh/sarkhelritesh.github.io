---
title: Selected publications
description: "Selected publications by Ritesh Sarkhel on agentic AI, large language models and information extraction, at ICLR, EMNLP, NeurIPS, SIGDIAL and VLDB."
permalink: /publications/
---
For a more complete list, see my [Google Scholar profile]({{ site.author.scholar }}).
{% assign years = site.data.publications | group_by: "year" %}
{% for y in years %}
<h2>{{ y.name }}</h2>
<ul class="pubs">
{%- for p in y.items %}
  <li>
    {% assign link = p.url | default: p.pdf %}{% if link %}<a class="title" href="{{ link | relative_url | escape }}">{{ p.title }}</a>{% else %}<span class="title">{{ p.title }}</span>{% endif %}<br>
    {% if p.authors %}{{ p.authors | replace: ". ", ".&nbsp;" | replace: "R.&nbsp;Sarkhel", "<strong>R.&nbsp;Sarkhel</strong>" }}<br>{% endif %}
    <em>{{ p.venue }}</em>{% if p.details %}, {{ p.details }}{% endif %}
    {%- if p.pdf or p.slides %}
    <div class="more">{% if p.pdf %}<a href="{{ p.pdf | relative_url }}" aria-label="PDF: {{ p.title | escape }}">PDF</a>{% endif %}{% if p.slides %}<a href="{{ p.slides | relative_url }}" aria-label="Slides: {{ p.title | escape }}">Slides</a>{% endif %}</div>
    {%- endif %}
    {%- if p.summary %}
    <details><summary>Summary</summary><p>{{ p.summary }}</p></details>
    {%- endif %}
  </li>
{%- endfor %}
</ul>
{% endfor %}
