---
title: Courses
description: "Courses taught by Ritesh Sarkhel at IIT Kharagpur, including Advanced Machine Learning, Introduction to Agentic AI and Scalable Data Mining."
permalink: /courses/
---
{% for group in site.data.courses %}
<h2>{{ group.term }}</h2>
<ul>
{%- for c in group.courses %}
  <li><strong>{{ c.name }}</strong>{% if c.code %} ({{ c.code }}){% endif %}{% if c.note %}, {{ c.note }}{% endif %}{% if c.syllabus %} &middot; <a href="{{ c.syllabus | relative_url }}" aria-label="Syllabus for {{ c.name }}">Syllabus</a>{% endif %}{% if c.url %} &middot; <a href="{{ c.url }}" aria-label="Course page for {{ c.name }}">Course page</a>{% endif %}</li>
{%- endfor %}
</ul>
{% endfor %}
