---
title: "三次读取 obj.x，getter 为什么只执行了两次？"
description: 把 getter 的返回值也改成 undefined，三次读取的结果就一样了。怎么知道哪一次读到了原型上的属性？多打一行日志，还可能把答案改了。
date: 2026-12-21
tags:
  - 知识
  - JavaScript
badges: [featured]
draft: false
---

## 「🧪 一道有趣的 JavaScript 题」

下面三行 `console.log` 一模一样。先别急着跑，猜猜哪一行没调到 getter？

```js
let reads = 0
const base = {
  get x() {
    reads++
    return 7
  },
}

const obj = Object.create(base)
console.log(obj.x, reads)

Object.defineProperty(obj, 'x', {
  value: undefined,
  configurable: true,
})
console.log(obj.x, reads)

delete obj.x
console.log(obj.x, reads)
```

每一行都先读 `obj.x`，再读计数器 `reads`。跑一下，打印出来的是这三行。

```text
7          1
undefined  1
7          2
```

第二行的计数还停在 1。你可以顺手把 `return 7` 改成 `return undefined`，再跑一遍。左边一列全是 `undefined`，右边还是 1、1、2。

要是去掉右边这一列，光看 `obj.x` 的值，还真看不出来哪次执行了 getter。

## 「属性是怎么查找的」

先看第一行。用 `Object.create(base)` 创建出来的 `obj`，自己一个属性都没有。它跟 `base` 的关系，沿着箭头看就清楚了。

```text
obj ──→ base ──→ Object.prototype ──→ null
         │
         └─ get x() { … }
```

读 `obj.x` 时，先在 `obj` 自己身上找 `x`，没找到，顺着箭头去它的原型 `base` 上找。这里就有一个 `x`，调用它的 getter，`reads` 加了 1，返回 7。

对 `base` 来说，`x` 是自有属性。对 `obj` 来说，`x` 是继承来的。读完这一回，`obj` 身上仍然没有 `x`。

如果读的是 `obj.y`，这两个对象上都没有 `y`，还得接着去 `Object.prototype` 上找。它也没有，再往上就是 `null`，原型链到头了。这时候读到的也是 `undefined`。

那第二次读 `obj.x` 的时候，查找也走到了尽头吗？`base` 上明明还有个 `x` 呢。

## 「undefined 为什么也能遮蔽属性」

再看中间那几行。把 `Object.defineProperty` 里的 `undefined` 换成 8，第二次读到 8，应该挺好理解。毕竟我们刚刚给 `obj` 自己加了个 `x`。

换回 `undefined`，这个 `x` 还在不在？

在。要看清这一步发生了什么，先把原型上的 getter 搁在一边，拿个空对象就能试。

```js
const obj = {}
console.log(Object.getOwnPropertyDescriptor(obj, 'x'))
Object.defineProperty(obj, 'x', { value: undefined, configurable: true })
console.log(Object.getOwnPropertyDescriptor(obj, 'x'))
```

第一次查到的是 `undefined`。第二次打印出来的东西就多了。

```text
{
  value: undefined,
  writable: false,
  enumerable: false,
  configurable: true
}
```

这一整块叫属性描述符，记录着属性的值、能不能改写、能不能枚举、能不能重新配置。第一次，`obj` 自己没有 `x`，所以拿不到描述符。第二次，描述符已经拿到了，里面的 `value` 恰好是 `undefined`。

**只有在当前对象上找不到这个属性，才需要往原型上找。** 这里已经在 `obj` 上找到了，`base` 上的同名属性就被遮住了。

| 操作 | 查找或删除的位置 | 读到的值 | `reads` |
| --- | --- | --- | --- |
| 第一次读 | `base` | `7` | 1 |
| 第二次读 | `obj` | `undefined` | 1 |
| `delete obj.x` | `obj` | 没有读取 | 1 |
| 第三次读 | `base` | `7` | 2 |

开头特意写了 `configurable: true`，就是为了让这个新加的属性可以被删除。省掉这一行，`Object.defineProperty` 新增的属性默认就删不掉了。[删除属性](https://tc39.es/ecma262/multipage/ordinary-and-exotic-objects-behaviours.html#sec-ordinarydelete)这一步用不着读它的值。等到第三次读，查找才又走到了 `base`。

顺便说一下，这里能不能图省事，把 `Object.defineProperty` 那几行换成 `obj.x = undefined`？

这个例子里不行。赋值时也会找到 `base` 上的访问器，它只有 getter，没有 setter，[写入会失败](https://tc39.es/ecma262/multipage/ordinary-and-exotic-objects-behaviours.html#sec-ordinarysetwithowndescriptor)。严格模式下会抛出 `TypeError`。非严格模式下这句赋值没起作用，`obj` 身上没添上 `x`，三次读取倒是都能调到 getter 了。

## 「规范里是怎么写的」

普通对象读取属性时，内部方法 `[[Get]]` 用的是 ECMAScript 规范里的 [OrdinaryGet](https://tc39.es/ecma262/multipage/ordinary-and-exotic-objects-behaviours.html#sec-ordinaryget)。沿着刚才那条原型链，把每一层要做的判断画出来，大致是这样。

```text
当前对象有这个自有属性吗？
├─ 没有 → 还有原型吗？
│         ├─ 有 → 到原型上重复这一步
│         └─ 没有 → 返回 undefined
└─ 有 → 是哪种属性？
         ├─ 数据属性 → 返回 value
         └─ 访问器属性 → 有 getter 吗？
                         ├─ 有 → 调用它，返回调用结果
                         └─ 没有 → 返回 undefined
```

`obj` 上用 `value` 定义的 `x` 是数据属性，`base` 上用 `get x()` 定义的 `x` 是访问器属性。知道这两条路怎么走，开头那道题就解完了。

如果你还想知道 getter 里的 `this` 指向谁，可以看一下这段简化的伪代码。留意递归时传下去的第三个参数。

```text
OrdinaryGet(current, key, receiver):
  desc = current.[[GetOwnProperty]](key)
  if desc is undefined:
    parent = current.[[GetPrototypeOf]]()
    if parent is null: return undefined
    return parent.[[Get]](key, receiver)

  if desc is a data descriptor: return desc.[[Value]]
  if desc.[[Getter]] is undefined: return undefined
  return Call(desc.[[Getter]], receiver)
```

读 `obj.x` 时，`current` 和 `receiver` 一开始都是 `obj`。找到 `base` 那一层，`current` 换成了 `base`，`receiver` 还是 `obj`。最后那句 `Call` 就用它做 getter 的 `this`。

把两个对象的名字都写上，跑一次就能看出区别。

```js
const base = {
  name: 'base',
  get x() {
    return this.name
  },
}
const obj = Object.create(base)
obj.name = 'obj'

console.log(base.x) // base
console.log(obj.x) // obj
```

## 「只给子类加了个 setter」

假设商品类里有个读价格的 getter。现在有一批特价商品，改价时要校验一下金额。父类里已经写过怎么读了，子类里只补个 setter，行不行？

```js
class Product {
  constructor(price) {
    this._price = price
  }

  get price() {
    return this._price
  }
}

class SaleProduct extends Product {
  // eslint-disable-next-line accessor-pairs -- 故意只写 setter，看看读价格时会发生什么
  set price(value) {
    if (value < 0)
      throw new RangeError('价格不能为负数')
    this._price = value
  }
}

const item = new SaleProduct(100)
item.price = 80
console.log(item._price) // 80
console.log(item.price) // undefined
```

80 明明写进去了，怎么读不出来？

沿着刚才那张图走一遍。实例 `item` 自己只有 `_price`。再往上，`SaleProduct.prototype` 上已经有了 `price`，查找到此为止。这个访问器只有 setter，读它就得到 `undefined`。再上一层的 `Product.prototype` 倒是有 getter，可惜走不到那儿了。

换句话说，JavaScript 找到的是一整个 `price` 属性，没把父类的 getter 和子类的 setter 拼成一对。

示例里特意给 setter 加了一行注释。去掉它，博客项目里的 ESLint 就会报 `Getter is not present for class setter 'price'`。这回 [accessor-pairs](https://eslint.org/docs/latest/rules/accessor-pairs) 提醒得很准。

想沿用父类的读法，在子类里补一个 `get price() { return super.price }` 就行，那行注释也可以删了。[super.price](https://developer.mozilla.org/zh-CN/docs/Web/JavaScript/Reference/Operators/super) 从父类原型开始找，调用 getter 时的 `this` 仍然是 `item`。再读 `item.price`，拿到的就是刚写进去的 80。

## 「🔍 怎么查，又不多调一次 getter」

回到开头那道题。假如你在 `delete obj.x` 后面顺手加一句 `console.log(obj.x)`，想确认原型上的 getter 还在不在，最后的 `reads` 就变成了 3。

如果只想确认自有属性删干净了没有，查一下 `Object.hasOwn(obj, 'x')` 就够了。想知道下一次读取会用到谁的 getter，可以沿着原型链逐层查[属性描述符](https://developer.mozilla.org/zh-CN/docs/Web/JavaScript/Reference/Global_Objects/Object/getOwnPropertyDescriptor)。

```js
function findProperty(obj, key) {
  let current = obj
  while (current !== null) {
    const desc = Object.getOwnPropertyDescriptor(current, key)
    if (desc !== undefined)
      return { owner: current, desc }
    current = Object.getPrototypeOf(current)
  }
}

let reads = 0
const base = {
  get x() {
    return ++reads
  },
}
const obj = Object.create(base)
const hit = findProperty(obj, 'x')

console.log(hit.owner === base) // true
console.log(typeof hit.desc.get) // function
console.log(reads) // 0
console.log(obj.x) // 1
```

`hit.desc.get` 拿到的是函数本身，到这儿 `reads` 还是 0。如果整条链上都找不到这个属性，`findProperty` 会返回 `undefined`，使用前记得先判断一下。

这段代码只考虑普通对象。原型链里如果有 `Proxy`，连[查询描述符](https://developer.mozilla.org/zh-CN/docs/Web/JavaScript/Reference/Global_Objects/Proxy/Proxy/getOwnPropertyDescriptor)和[取原型](https://developer.mozilla.org/zh-CN/docs/Web/JavaScript/Reference/Global_Objects/Proxy/Proxy/getPrototypeOf)都可能执行你写的拦截函数。

最后这个 getter 每读一次，返回的数就多 1。要是为了打日志先读了一遍，后面的代码拿到的就该是 2 了。

所以，想知道刚才那一次读到了什么，我会把 `const value = obj.x` 里的 `value` 打出来。再写一句 `console.log(obj.x)`，看到的可就是下一次的结果了。
