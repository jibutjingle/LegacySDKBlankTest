# RV SDK Configuration Flavor file format.

Configurations flavors are a way to tweak default _vanilla_ SDK configuration
by describing how to _patch_ specific configuration files.

They allow DOM modification of **JSon** and **XML** files.

## General format.

Flavors are described using **Json** format, accepting C++ like comments (**//**).

    // Some.flavor
    {
        "meta": {
            "description": "Some description for this flavor."
        }
        ,"some-config-file": [  // <- this opens a list of patch for that target config file.
            {   // This is a patch, composed by a 'selector' and a list of operations (actions).
                "target": "<<A DOM node selector expression>>"
                ,"operation": "<<DOM modifiers commands sequence>>"
            }
        ]
        ,"some-other-config-file": [
            {
                "target": "<<A DOM node selector expression>>"
                ,"operation": "<<DOM modifiers commands sequence>>"
            }
        ]
    }

Each config file entry is an array of "patches" to apply.
Each patch specify what to do on which node(s).
The _target_ patch field is a DOM node selector.
The _operation_ patch field can be a string OR an array of strings, to describe how to "patch" the selected node(s).

### Generic usage:

**WARNING:** We recognized several format (Xml and JSon). The selection syntax, AND the available DOM manipulation functions are
specific to each format.

The format is automatically chosen by the file tag extension if possible. But as the file might have another extension, you
can explicitly specify the format as a post name 'suffix':

    [...]
        ,"a-config-with-unknown.extension<xml>": [
            {
                "target": "<xml><selector><syntax enable='true'>"
                ,"operation": "SetAttributes( 'enable' ,'false' )"
            }
        ]
    [...]

or

    [...]
        ,"a-config-with-unknown.extension<json>": [
            {
                "target": ".'json'.'selector'.'syntax'.'enable'"
                ,"operation": "Replace( 'true' ,'false' )"
            }
        ]
    [...]

**_OPERATION (Actions):_**

Although the function set depends on the DOM format, the syntax for the operations to apply are always the same:

Function identifiers follows the classic "C style".

Arguments can be of type:
 * _string_, and can be quoted either way by **'** or by **"** (to allow few escape when writing them within Json)
 * _object reference_, the most used one is _**this**_ referencing the current selected node
 * _binding_, this is a special key-value type, with symtax being: _'key': expression-as-string_

Some generic examples:

    SomeFunction();
    AFunctionTargetingANode( this );
    AFunctionWithATargetAndAStringValue( this ,'foo' );
    aNewRef = SomeFunctionCreatingANewRef( this ,'fee' );
    AFunctionWithBindings( aNewRef ,'binding1':'value1' ,'binding2':'value2' );
    AFunctionWithADynamicBinding( aNewRef ,'binding1':SomeStringReturningFunction() );


Each 'step' of sequence of functions is separated by a semi-colon **(;)**. The tailing semi-colon is optional.

_Note:_ Features of operations will be extended in the future to give more control on the "patch maker".

    FunctionA( 'A parameter' ,'another parameter' );
    FunctionB( 'Yet another parameter' ,'another parameter again' );
    FunctionC()

The Json _**"operation"**_ entry can be either a single string, OR an array of strings, to allow you to write more readable sequences.

        ,"foo": [
            {
                "target": "<<fee>>"
                ,"operation": "SomeOp( 'a' ,'b' )"
            }
        ]

or

        ,"foo": [
            {
                "target": "<<fee>>"
                ,"operation": [
                    "SomeOp( 'a' ,'b' );"
                    ,"NextOp( 'c' ,'d' );"
                    ,"ThenOp( 'e' );"
                    ,"Finally( )"
                ]
            }
        ]


## XML specific syntax and commands:

### XML node selection:

Simply: <code>"\<some>\<nodes>\<which can='have attribute constraint'>\<to>\<TheTarget>"</code>

### XML DOM commands:

* _SetAttributes( targetNode ,'attribute-name1':'value1' [,'attribute-name3':'value2' [...]])_ => sets one or more attributes values.
* _NewNode( parentNode ,'new-node-name' )_ => returns a reference to the new node.
* _RemoveNode( targetNode )_ => removes the target node from DOM.
* [proposition:] _NewComment( parentNode ,'Some comment string...' )_ => Inject an XML comment.

## JSon specific syntax and commands:

### JSon node selection:

Simply: <code>".'Some'.'Fields'.[*].'Target'"</code>

### JSon DOM commands:

* _Replace( 'pattern' ,'substitute' )_ => Replaces pattern in the current (_this_) string attribute.
* [proposition:] _NewAttribute( parentObject ,'AttributeName':'Some Value' )_
* [proposition:] _RemoveAttribute( parentObject ,'AttributeName' )_

## Advanced usage:

### Cooking directory:
If you want to generate the _cooked_ files at another location than the default SDK one, for development/test purposes, you
can override the _cooked directory_ using the environment variable **ARTANIM_COOKED_DIR**.

## Flavor example:

Here is a custom flavor example, for the DMX configuration:

Filename: _AddCustomHaptic.flavor_

    {
        "meta": {
            "description": "Add custom haptic example"
        },
        "dmx_config.xml": [
            {
                // Typical DMX haptic device addition,
                // the important below values to tweak are:
                //   'name':'custom_haptic_ex1'
                //   'channel':'123'
                "target": "<DmxConfig><Devices>",
                "operation": [
                    "dev = NewNode( this, 'Device');",
                    "SetAttributes( dev, 'name':'custom_haptic_ex1', 'type':'scent', 'disabled':'false');",
                    "SetAttributes( NewNode(NewNode(dev, 'Channels'), 'Channel'), 'universe':'1', 'channel':'123', 'value':'0', 'name':'scent', 'mapping':'default_scent');"
                ],
            }
        ]
    }
