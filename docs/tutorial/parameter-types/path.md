# Path

You can declare a *CLI parameter* to be a standard Python [`pathlib.Path`](https://docs.python.org/3/library/pathlib.html#basic-use).

This is what you would do for directory paths, file paths, etc:

{* docs_src/parameter_types/path/tutorial001.py hl[1,10] *}

And again, as you receive a standard Python `Path` object the same as the type annotation, your editor will give you autocompletion for all its attributes and methods.

Check it:

<div class="termy">

```console
// No config
$ uv run python main.py

Aborted.
No config file

// Pass a config that doesn't exist
$ uv run python main.py --config config.txt

The config doesn't exist

// Now create a quick config
$ echo "some settings" > config.txt

// And try again
$ uv run python main.py --config config.txt

Config file contents: some settings

// And with a directory
$ uv run python main.py --config ./

Config is a directory, will use all its config files
```

</div>

## Path validations

You can perform several validations for `Path` *CLI parameters*:

* `exists`: if set to true, the file or directory needs to exist for this value to be valid. If this is not required and a file does indeed not exist, then all further checks are silently skipped.
* `file_okay`: controls if a file is a possible value.
* `dir_okay`: controls if a directory is a possible value.
* `writable`: if true, a writable check is performed.
* `readable`: if true, a readable check is performed.
* `resolve_path`: if this is true, then the path is fully resolved before the value is passed onwards. This means that it’s absolute and <abbr title="symbolic links, also known as shortcuts. Links in a file system that point to other location. For example, some applications when installed create symlinks in the desktop to launch them.">symlinks</abbr> are resolved.

/// note | Technical Details

It will not expand a tilde-prefix (something with `~`, like `~/Documents/`), as this is supposed to be done by the shell only.

///

For example:

{* docs_src/parameter_types/path/tutorial002.py hl[14:19] *}

Check it:

<div class="termy">

```console
$ uv run python main.py --config config.txt

Usage: main.py [OPTIONS]
Try "main.py --help" for help.

Error: Invalid value for '--config': file 'config.txt' does not exist.

// Now create a quick config
$ echo "some settings" > config.txt

// And try again
$ uv run python main.py --config config.txt

Config file contents: some settings

// And with a directory
$ uv run python main.py --config ./

Usage: main.py [OPTIONS]
Try "main.py --help" for help.

Error: Invalid value for '--config': file './' is a directory.
```

</div>

### Advanced `Path` configurations

/// warning | Advanced Details

You probably won't need these configurations at first, you may want to skip it.

They are used for more advanced use cases.

///

* `allow_dash`: If this is set to True, a single dash to indicate standard streams is permitted.
* `path_type`: optionally a string type that should be used to represent the path. The default is `None` which means the return value will be either bytes or unicode depending on what makes most sense given the input data.

## Path validations with Pydantic

Imagine you want to make a backup of a directory using a config file.

You can use Pydantic's `FilePath` for the config file and `DirectoryPath` for the directory. Both have to exist.

And for the backup you can use `NewPath` to make sure the path doesn't exist yet and its parent directory does.

{* docs_src/parameter_types/path/tutorial003.py hl[2,8] *}

In all three cases your function receives a standard Python `Path` object.
