---
title: Courses
description: "Courses taught by Ritesh Sarkhel at IIT Kharagpur, including Advanced Machine Learning, Introduction to Agentic AI and Scalable Data Mining."
permalink: /courses/
---
{% for group in site.data.courses %}
<h2>{{ group.term }}</h2>
<ul>
{%- for c in group.courses %}
  <li><strong>{% if c.url %}<a href="{{ c.url }}">{{ c.name }}</a>{% else %}{{ c.name }}{% endif %}</strong>{% if c.code %} ({{ c.code }}){% endif %}{% if c.note %}, {{ c.note }}{% endif %}{% if c.syllabus %} &middot; <a href="{{ c.syllabus | relative_url }}" aria-label="Syllabus for {{ c.name }}">Syllabus</a>{% endif %}</li>
{%- endfor %}
</ul>
{% endfor %}
