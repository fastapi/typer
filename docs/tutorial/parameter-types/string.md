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

## Validate the number of items

For a collection like a `list`, `min_length` and `max_length` check how many items it has.

To check the length of each string or apply a `pattern` to it, use Pydantic's `Field()` inside `Annotated` for the item type.

{* docs_src/parameter_types/string/tutorial002.py hl[8,12] *}

Here, you have to pass at least two users, and each username must have at least three characters.

<div class="termy">

```console
$ uv run python main.py --user Rick --user Morty

Hello Rick
Hello Morty
```

</div>
