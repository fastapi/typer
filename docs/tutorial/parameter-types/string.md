# String

You can use `min_length` and `max_length` to set the minimum and maximum number of characters in a string.

You can also use `pattern` to check that the string matches a regular expression.

{* docs_src/parameter_types/string/tutorial001.py hl[10:11] *}

Here, the username must have between 3 and 12 characters, and the country code must be exactly two uppercase letters.

<div class="termy">

```console
$ uv run python main.py Rick --country US

Rick from US
```

</div>
