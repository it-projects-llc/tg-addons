===============================================
 eCommerce customizations for Tribal Gathering
===============================================

* In shop/address page

  * Hides "VAT" and "Company name" fields

  * Hides "email" field for registered user

* In shop/payment page

  * Stop customer requiring to set shipping address and setting delivery method

* For rental products (enterprise):

  * fixes product configurator modal showing incorrect period, that user did not choose

* In website form:

  * Added "actions -> Show customer journals".
    Visible only for users with enabled accounting features

Partner barcode requirement for product
---------------------------------------

- Create or open existing product

- Make sure, it can be sold and it is published

- In "Sales" tab, "eCommerce Shop" section enable "Is Partner Barcode Required" and save

- In ``Website`` -> ``eCommerce`` -> ``Customers`` find contact of your customer contact, and wipe barcode

- In eCommerce shop (``/shop``) add this product to cart

- Go to payment page (``/shop/payment``)

- RESULT: you will see warning about empty barcode

- In ``Website`` -> ``eCommerce`` -> ``Customers`` find contact of your customer contact, and input non-empty barcode

- Go back to payment page (``/shop/payment``)

- RESULT: previous warning will disappear

Credits
=======

Contributors
------------

* `Eugene Molotov <https://github.com/em230418>`__

Sponsors
--------

* `Tribal Gathering <https://www.tribalgathering.com/>`__

Maintainers
-----------

* `IT-Projects LLC <https://it-projects.info>`__
