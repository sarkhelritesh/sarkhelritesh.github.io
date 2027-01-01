---
title: Courses
description: "Courses taught by Ritesh Sarkhel at IIT Kharagpur, including Advanced Machine Learning, Introduction to Agentic AI and Scalable Data Mining."
permalink: /courses/
---
{% for group in site.data.courses %}
{% if group.tentative %}{% assign label = "Tentative Syllabus" %}{% else %}{% assign label = "Syllabus" %}{% endif %}<h2>{{ group.term }}</h2>
<ul class="courses">
{%- for c in group.courses %}
  <li><strong>{{ c.name }}</strong>{% if c.code %} ({{ c.code }}){% endif %}{% if c.note %}, {{ c.note }}{% endif %}{% if c.syllabus %} &middot; <a href="{{ c.syllabus | relative_url }}" aria-label="{{ label }} for {{ c.name }}">{{ label }}</a>{% endif %}</li>
{%- endfor %}
</ul>
{% endfor %}
