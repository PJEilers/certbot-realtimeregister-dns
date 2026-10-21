"""
The `~certbot-dns-realtimeregister:dns-realtimeregister` plugin automates the
process of completing a ``dns-01`` challenge (`~acme.challenges.DNS01`) by
creating, and subsequently removing, TXT records using the Realtime Register API.

Named Arguments
---------------

==========================================  ===================================
``--dns-realtimeregister-credentials``      Realtime Register credentials INI
                                            file. (Required)
``--dns-realtimeregister-propagation-seconds``  The number of seconds to wait for
                                            DNS to propagate before asking the
                                            ACME server to verify the DNS
                                            record. (Default: 60)
==========================================  ===================================

Credentials
-----------

Use of this plugin requires an API key, which can be generated on your profile
page in the Realtime Register portal.

.. code-block:: ini
   :name: credentials.ini
   :caption: Example credentials file:

   # Realtime Register API key
   dns_realtimeregister_api_key = AetWiqG3cMTW57dsPjFRr83R4gALWpVJ89ZE4yJ4FC4=
   # Optional, defaults to production. Use the OT&E environment for testing:
   # dns_realtimeregister_api_url = https://api.yoursrs-ote.com

The path to this file can be provided interactively or using the
``--dns-realtimeregister-credentials`` command-line argument. Protect it with
``chmod 600``; anyone with this key can modify your DNS zones.

Examples
--------

.. code-block:: bash

   certbot certonly \\
     --authenticator dns-realtimeregister \\
     --dns-realtimeregister-credentials ~/.secrets/certbot/realtimeregister.ini \\
     -d example.com \\
     -d '*.example.com'
"""
