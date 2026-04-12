import type { MessageInstance } from 'antd/es/message/interface'

let _message: MessageInstance

export function setMessageInstance(instance: MessageInstance) {
  _message = instance
}

export const message = new Proxy({} as MessageInstance, {
  get(_, prop) {
    return _message[prop as keyof MessageInstance]
  },
})
